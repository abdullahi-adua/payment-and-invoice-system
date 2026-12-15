from rest_framework import viewsets
from.serializers import ClientSerializer, LineItemSerializer,InvoiceSerializer, PaymentSerializer
from .models import Client, LineItem, Invoice, Payment
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.exceptions import PermissionDenied

import os
import requests
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from django.shortcuts import get_object_or_404

import hmac
import hashlib
import json
from django.conf import settings
from django.views.decorators.csrf import csrf_exempt
from django.utils.decorators import method_decorator
from django.utils import timezone

from .tasks import generate_pdf_and_send_email


# Create your views here.

class ClientViewSet(viewsets.ModelViewSet):
    serializer_class = ClientSerializer
    queryset = Client.objects.all()
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def get_queryset(self):
        return Client.objects.filter(user= self.request.user)

class LineItemViewSet(viewsets.ModelViewSet):
    serializer_class = LineItemSerializer
    queryset = LineItem.objects.all()
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        invoice = serializer.validated_data.get("invoice")
        
        if invoice.user != self.request.user:
            raise PermissionDenied("You cannot add items to an invoice you do not own.")

        serializer.save()

    def get_queryset(self):
        return LineItem.objects.filter(invoice__user= self.request.user)

class InvoiceViewSet(viewsets.ModelViewSet):
    serializer_class = InvoiceSerializer
    queryset = Invoice.objects.all()
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    def get_queryset(self):
        return Invoice.objects.filter(user= self.request.user).prefetch_related("line_items")

class PaymentViewSet(viewsets.ModelViewSet):
    serializer_class = PaymentSerializer
    queryset = Payment.objects.all()
    permission_classes = [IsAuthenticated]
    http_method_names = ["get", "head", "options" ]

    def get_queryset(self):
        return Payment.objects.filter(invoice__user= self.request.user)

# For Paystack
class PayInvoiceView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, pk):
        
        invoice = get_object_or_404(Invoice, pk=pk, user=request.user)

        if invoice.status == "paid":
            return Response(
                {"detail": "Invoice is already paid."}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        paystack_secret_key = os.getenv("PAYSTACK_SECRET_KEY")
        
        headers = {
            "Authorization": f"Bearer {paystack_secret_key}",
            "Content-Type": "application/json"
        }

        amount_in_subunit = int(invoice.total_amount * 100)
        data = {
            "email": invoice.client.email,
            "amount": amount_in_subunit,
            "reference": f"INV_{invoice.invoice_number}_{invoice.user.id}",
            "callback_url": f"{os.getenv('SITE_URL', 'http://127.0.0.1:8000')}/api/invoice/"
        }

        try:
            response = requests.post(
                "https://api.paystack.co/transaction/initialize",
                json=data,
                headers=headers,
                timeout=10 
            )
            
            if response.status_code == 200:
                response_data = response.json()
                
                authorization_url = response_data["data"]["authorization_url"]
                                
                return Response(
                    {"authorization_url": authorization_url},
                    status=status.HTTP_200_OK
                )
            else:
                return Response(
                    {"detail": "Paystack error", "paystack_response": response.json()},
                    status=status.HTTP_400_BAD_REQUEST
                )

        except requests.exceptions.RequestException as e:
            return Response(
                {"detail": f"Failed to connect to Paystack: {str(e)}"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

@method_decorator(csrf_exempt, name='dispatch')
class PaystackWebhookView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        paystack_signature = request.headers.get('x-paystack-signature')
        if not paystack_signature:
            return Response({"detail": "No signature"}, status=status.HTTP_400_BAD_REQUEST)

        secret = os.getenv("PAYSTACK_SECRET_KEY").encode('utf-8')
        hash_obj = hmac.new(secret, request.body, hashlib.sha512).hexdigest()
        
        if hash_obj != paystack_signature:
            return Response({"detail": "Invalid signature"}, status=status.HTTP_400_BAD_REQUEST)

        payload = json.loads(request.body)

        if payload['event'] == 'charge.success':
            data = payload['data']
            reference = data['reference']
            
            if Payment.objects.filter(paystack_reference=reference).exists():
                return Response({"detail": "Already processed"}, status=status.HTTP_200_OK)

            try:
                if reference.startswith("INV_"):
                    invoice_number = reference.split('_')[1]
                    invoice = Invoice.objects.get(invoice_number=invoice_number)
                else:
                    return Response({"detail": "Unknown reference format"}, status=status.HTTP_400_BAD_REQUEST)

                Payment.objects.create(
                    invoice=invoice,
                    user=invoice.user,
                    paystack_reference=reference,
                    amount=invoice.total_amount,
                    currency=invoice.currency,
                    status='succeeded',
                    paid_at=timezone.now(),
                    webhook_payload=payload
                )
                
                invoice.status = 'paid'
                invoice.save()
                generate_pdf_and_send_email.delay(invoice.id)
                
                return Response({"detail": "Payment processed"}, status=status.HTTP_200_OK)

            except Invoice.DoesNotExist:
                return Response({"detail": "Invoice not found"}, status=status.HTTP_404_NOT_FOUND)
            except Exception as e:
                return Response({"detail": f"Error: {str(e)}"}, status=status.HTTP_400_BAD_REQUEST)

        return Response({"detail": "Event ignored"}, status=status.HTTP_200_OK)
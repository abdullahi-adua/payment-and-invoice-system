from rest_framework import viewsets
from.serializers import ClientSerializer, LineItemSerializer,InvoiceSerializer, PaymentSerializer
from .models import Client, LineItem, Invoice, Payment
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import PermissionDenied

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

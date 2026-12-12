from rest_framework import serializers
from .models import Client, LineItem, Invoice, Payment

class ClientSerializer(serializers.ModelSerializer):
    class Meta:
        model = Client
        fields = ["id", "name", "email", "created_at"]
        read_only_fields = ["id","created_at"]


    def validate_email(self, value):
        request = self.context.get('request')
        if request and request.user.is_authenticated:
            if Client.objects.filter(user=request.user, email=value).exists():
                raise serializers.ValidationError("You already have a client with this email address.")
        return value
class LineItemSerializer(serializers.ModelSerializer):
    invoice = serializers.PrimaryKeyRelatedField(
        queryset=Invoice.objects.all(),
        required=False
    )
    class Meta:
        model = LineItem
        fields = ["id","invoice", "description", "quantity", "unit_price", "line_total", "created_at"]
        read_only_fields = ["id","created_at", "line_total"]

class InvoiceSerializer(serializers.ModelSerializer):
    client = ClientSerializer(read_only=True)

    client_id = serializers.PrimaryKeyRelatedField(
        queryset= Client.objects.all(),
        source= "client",
        write_only= True
    )

    line_items = LineItemSerializer(many=True)

    def create(self, validated_data):
        line_items_data = validated_data.pop("line_items")
        invoice = Invoice.objects.create(**validated_data)

        for item_data in line_items_data:
            LineItem.objects.create(invoice=invoice, **item_data)
            
        return invoice
    class Meta:
        model = Invoice
        fields = ["id","client", "client_id", "invoice_number",
                  "status", "currency", "due_date", "total_amount",
                  "line_items", "created_at", "updated_at"
                  ]
        read_only_fields = ["id", "client", "status", "total_amount",
                            "created_at", "updated_at","invoice_number"]


    def validate_client_id(self, value):
        request = self.context.get('request')
        if request and value.user != request.user:
            raise serializers.ValidationError("You can only use your own clients.")
        return value

class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ["id", "invoice", "paystack_reference", "amount",
                  "currency", "status", "paid_at", "webhook_payload",
                  "created_at", "updated_at"
                  ]
        read_only_fields = ["id", "invoice", "paystack_reference", "paid_at", "webhook_payload", "created_at", "updated_at"]
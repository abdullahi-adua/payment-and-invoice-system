from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator
from decimal import Decimal

import uuid
# Create your models here.

class Client(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             on_delete=models.PROTECT, related_name="client")
    name = models.CharField(max_length=100)
    email = models.EmailField(max_length=100)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} - {self.user.username}"

    class Meta:
        constraints = [models.UniqueConstraint(fields=["email", "user"],
                                               name= "unique_email_per_user" )
                    ]
class Invoice(models.Model):
    STATUS_TYPE = [
        ("draft", "Draft"),
        ("sent", "Sent"),
        ("paid", "Paid"),
        ("overdue", "Overdue")
        ]
    user = models.ForeignKey(
            settings.AUTH_USER_MODEL,
            on_delete=models.PROTECT,
            related_name="invoices"
        )
    client = models.ForeignKey(Client, on_delete=models.PROTECT, related_name= "invoices")
    invoice_number = models.CharField(max_length=20, unique=True, blank=True)
    status = models.CharField(
        max_length=10,
        choices=STATUS_TYPE,
        default="draft"
        )
    currency = models.CharField(
        max_length=3,
        choices=[("NGN", "NGN")]
    )
    due_date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def save(self, *args, **kwargs):
        if not self.invoice_number:
            # Generate a unique invoice number
            self.invoice_number = f"INV-{uuid.uuid4().hex[:8].upper()}"
        super().save(*args, **kwargs)


    @property
    def total_amount(self):
        return sum(item.line_total for item in self.line_items.all())

    def __str__(self):
        return f"Invoice {self.invoice_number} - {self.client.name}"
    class Meta:
            constraints = [models.UniqueConstraint(fields=["invoice_number", "client"],
                                                   name= "unique_invoice_per_client" )
                        ]

class LineItem(models.Model):
    invoice = models.ForeignKey(Invoice, on_delete=models.CASCADE, related_name="line_items")
    description = models.CharField(max_length=100, blank=True)
    quantity = models.IntegerField(validators=[MinValueValidator(1)])
    unit_price = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))]
    )
    created_at = models.DateTimeField(auto_now_add=True)
    @property
    def line_total(self):
        return self.quantity * self.unit_price

class Payment(models.Model):
    PAYMENT_STATUS_TYPE = [
        ("pending", "Pending"),
        ("succeeded", "Succeeded"),
        ("failed", "Failed"),
        ("refunded", "Refunded"),
    ]

    invoice = models.ForeignKey(
        Invoice,
        on_delete=models.PROTECT,
        related_name="payments"
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                                   on_delete=models.PROTECT, related_name="payments")
    paystack_reference = models.CharField(max_length=255, unique=True)
    amount = models.DecimalField(
    max_digits=12,
    decimal_places=2,
    validators=[MinValueValidator(Decimal("0.01"))]
)
    currency = models.CharField(max_length=3)
    status = models.CharField(
            max_length=10,
            choices=PAYMENT_STATUS_TYPE,
            default="pending"
        )
    webhook_payload = models.JSONField(null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(
        fields=["paystack_reference", "user"],
        name="unique_paystack_reference_per_user"
    )]
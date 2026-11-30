from django.contrib import admin
from .models import Client, LineItem, Invoice, Payment

# Register your models here.
@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display= ["id", "name", "user", "created_at"]
    list_filter= ["created_at"]
    search_fields = ["name", "user__username"]


@admin.register(LineItem)
class LineItemAdmin(admin.ModelAdmin):
    list_display= ["id","invoice","quantity","unit_price", "created_at"]
    list_filter = ["created_at"]
    search_fields = ["description"]

@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display= ["id","client","invoice_number", "status","total_amount", "created_at"]
    list_filter = ["created_at"]
    search_fields = ["invoice_number"]

@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display= ["id","invoice","paystack_reference", "status","amount", "created_at", "currency"]
    list_filter = ["status","paid_at", "created_at"]
    search_fields = ["paystack_reference"]


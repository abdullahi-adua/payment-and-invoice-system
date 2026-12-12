import factory
from django.contrib.auth.models import User
from .models import Client, Invoice, LineItem

class UserFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = User
    username = factory.Sequence(lambda n: f"user_{n}")
    email = factory.LazyAttribute(lambda obj: f"{obj.username}@example.com")

class ClientFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Client
    user = factory.SubFactory(UserFactory)
    name = "Test Client"
    email = "client@example.com"

class InvoiceFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = Invoice
    user = factory.SubFactory(UserFactory)
    client = factory.SubFactory(ClientFactory)
    invoice_number = factory.Sequence(lambda n: f"INV-TEST-{n}")
    currency = "NGN"
    due_date = "2026-12-31"

class LineItemFactory(factory.django.DjangoModelFactory):
    class Meta:
        model = LineItem
    invoice = factory.SubFactory(InvoiceFactory)
    description = "Test Item"
    quantity = 2
    unit_price = "50.00"
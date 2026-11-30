from django.urls import path
from . import views
from rest_framework.routers import DefaultRouter

router= DefaultRouter()
router.register(r"client", views.ClientViewSet, basename="client")
router.register(r"lineitem", views.LineItemViewSet, basename="lineitem")
router.register(r"invoice", views.InvoiceViewSet, basename="invoice")
router.register(r"payment", views.PaymentViewSet, basename="payment")

urlpatterns = router.urls + [
    path("invoice/<int:pk>/pay/", views.PayInvoiceView.as_view(), name="pay-invoice"),
    path("webhooks/paystack/", views.PaystackWebhookView.as_view(), name="paystack-webhook"),
]
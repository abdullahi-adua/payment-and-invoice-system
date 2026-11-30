from django.urls import path
from . import views, auth_views
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from .throttles import LoginRateThrottle, RefreshRateThrottle

router= DefaultRouter()
router.register(r"client", views.ClientViewSet, basename="client")
router.register(r"lineitem", views.LineItemViewSet, basename="lineitem")
router.register(r"invoice", views.InvoiceViewSet, basename="invoice")
router.register(r"payment", views.PaymentViewSet, basename="payment")


class ThrottledLoginView(TokenObtainPairView):
    throttle_classes = [LoginRateThrottle]

class ThrottledRefreshView(TokenRefreshView):
    throttle_classes = [RefreshRateThrottle]


urlpatterns = router.urls + [
    path("invoice/<int:pk>/pay/", views.PayInvoiceView.as_view(), name="pay-invoice"),
    path("webhooks/paystack/", views.PaystackWebhookView.as_view(), name="paystack-webhook"),
    path("auth/register/", auth_views.RegisterAPIView.as_view(), name="register"),
    path("auth/login/", ThrottledLoginView.as_view(), name= "login"),
    path("auth/refresh/", ThrottledRefreshView.as_view(), name= "refresh")
]
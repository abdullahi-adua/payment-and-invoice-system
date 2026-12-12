import pytest
from django.urls import reverse
from rest_framework.test import APIClient
from billing.factories import UserFactory, ClientFactory, InvoiceFactory

@pytest.mark.django_db
class TestInvoiceAPI:
    
    def setup_method(self):
        self.client = APIClient()
        self.user = UserFactory()
        self.client.force_authenticate(user=self.user)

    def test_create_invoice_with_nested_line_items(self):

        my_client = ClientFactory(user=self.user)
        url = reverse('invoice-list')
        data = {
            "client_id": my_client.id,
            "currency": "NGN",
            "due_date": "2026-12-31",
            "line_items": [
                {"description": "Item 1", "quantity": 2, "unit_price": "10.00"},
                {"description": "Item 2", "quantity": 1, "unit_price": "20.00"}
            ]
        }
        
        response = self.client.post(url, data, format='json')
        
        assert response.status_code == 201
        assert response.data['line_items'][0]['description'] == "Item 1"

        assert str(response.data['total_amount']) == "40.00"

    def test_cannot_use_other_users_client(self):

        other_user = UserFactory()
        other_client = ClientFactory(user=other_user)
        url = reverse('invoice-list')
        data = {
            "client_id": other_client.id,
            "currency": "USD",
            "due_date": "2026-12-31",
            "line_items": []
        }

        response = self.client.post(url, data, format='json')
        
        assert response.status_code == 400

@pytest.mark.django_db
class TestPayInvoiceAPI: 
    def setup_method(self):
        self.client = APIClient()
        self.user = UserFactory()
        self.client.force_authenticate(user=self.user)

    def test_cannot_pay_already_paid_invoice(self):
        my_client = ClientFactory(user=self.user)
        invoice = InvoiceFactory(client=my_client, user=self.user)

        invoice.status = "paid"
        invoice.save()


        response = self.client.post(f"/api/invoice/{invoice.id}/pay/")

        assert response.status_code == 400

    def test_pay_invoice_mocks_paystack(self, mocker):
        mock_post = mocker.patch('billing.views.requests.post')
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {
            "status": True,
            "data": {"authorization_url": "https://fake-paystack.com"}
        }

        my_client = ClientFactory(user=self.user)
        invoice = InvoiceFactory(client=my_client, user=self.user)

        response = self.client.post(f"/api/invoice/{invoice.id}/pay/")

        assert response.status_code == 200
        assert response.data["authorization_url"] == "https://fake-paystack.com"

    def test_anonymous_cannot_access_invoices(self):
        self.client = APIClient()

        response = self.client.get(f"/api/invoice/")
        response = self.client.get(f"/api/client/")
        response = self.client.get(f"/api/payment/")

        assert response.status_code == 401

    def test_user_cannot_see_other_users_invoice(self):
        other_user = UserFactory()
        invoice = InvoiceFactory(user=other_user)

        response = self.client.get(f"/api/invoice/{invoice.id}/")

        assert response.status_code == 404

    def test_reject_invalid_webhook_signature(self):
        payload = {"data": {"amount": 2000000,
                            "status": "success",
                            "reference": "INV_INV-D8708C13_1"},
                            "event": "charge.success"}

        response = self.client.post(f"/api/webhooks/paystack/",
                                    payload, format="json")

        assert response.status_code == 400
        assert "signature" in response.data['detail'].lower()

    def test_user_cannot_use_other_users_lineItem(self):

        other_user = UserFactory()
        other_client = ClientFactory(user=other_user)
        other_invoice = InvoiceFactory(client=other_client, user=other_user)

        payload = {
            "invoice": other_invoice.id,
            "description": "Item 1",
            "quantity": 2,
            "unit_price": "10.00"
        }

        response = self.client.post("/api/lineitem/", payload, format='json')

        assert response.status_code == 403
import io
from celery import shared_task
from django.core.mail import EmailMessage
from django.template.loader import get_template
from xhtml2pdf import pisa
from .models import Invoice

@shared_task
def generate_pdf_and_send_email(invoice_id):
    try:
        invoice = Invoice.objects.get(id=invoice_id)
        
        template = get_template('billing/invoice_pdf.html')
        html = template.render({'invoice': invoice})
        
        result = io.BytesIO()
        pdf = pisa.CreatePDF(html, dest=result)
        
        if pdf.err:
            return "Error generating PDF"
            
        email = EmailMessage(
            subject=f"Invoice {invoice.invoice_number} Paid",
            body=f"Dear {invoice.client.name}, thank you for your payment.",
            from_email="noreply@yourdomain.com",
            to=[invoice.client.email],
        )
        
        result.seek(0)
        email.attach(f"{invoice.invoice_number}.pdf", result.read(), "application/pdf")
        
        email.send()
        return f"Email sent to {invoice.client.email}"
        
    except Exception as e:
        return f"Error: {str(e)}"
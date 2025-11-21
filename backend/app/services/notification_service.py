import smtplib
import requests
from typing import List
from app.core.config import settings

class NotificationService:
    async def send_email_alert(self, recipients: List[str], subject: str, body: str):
        # Email implementation using SMTP
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            for recipient in recipients:
                server.sendmail(settings.SMTP_FROM, recipient, body)
    
    async def send_sms_alert(self, phone_numbers: List[str], message: str):
        # SMS implementation using a service like Twilio
        for phone in phone_numbers:
            requests.post(
                f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_SID}/Messages.json",
                auth=(settings.TWILIO_SID, settings.TWILIO_TOKEN),
                data={
                    "From": settings.TWILIO_FROM,
                    "To": phone,
                    "Body": message
                }
            )
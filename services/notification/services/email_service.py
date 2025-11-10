"""Email service (mock for development)"""
import logging

logger = logging.getLogger(__name__)

class EmailService:
    """Mock email service"""
    
    async def send_email(self, to: str, subject: str, body: str) -> bool:
        """Send email (mock)"""
        logger.info(f"📧 MOCK EMAIL: To={to}, Subject={subject}")
        logger.info(f"   Body: {body[:100]}...")
        # In production: use aiosmtplib or SendGrid
        return True

email_service = EmailService()


"""SMS service (mock)"""
import logging

logger = logging.getLogger(__name__)

class SMSService:
    """Mock SMS service"""
    
    async def send_sms(self, to: str, message: str) -> bool:
        """Send SMS (mock)"""
        logger.info(f"📱 MOCK SMS: To={to}")
        logger.info(f"   Message: {message[:100]}...")
        # In production: use Twilio
        return True

sms_service = SMSService()


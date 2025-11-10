from fastapi import APIRouter
from pydantic import BaseModel, EmailStr
from services.email_service import email_service
from services.sms_service import sms_service

router = APIRouter()

class EmailRequest(BaseModel):
    to: EmailStr
    subject: str
    body: str

class SMSRequest(BaseModel):
    to: str
    message: str

class NotificationResponse(BaseModel):
    success: bool
    message: str

@router.post("/email", response_model=NotificationResponse)
async def send_email(data: EmailRequest):
    """Send email notification"""
    success = await email_service.send_email(data.to, data.subject, data.body)
    return NotificationResponse(
        success=success,
        message=f"Email sent to {data.to}"
    )

@router.post("/sms", response_model=NotificationResponse)
async def send_sms(data: SMSRequest):
    """Send SMS notification"""
    success = await sms_service.send_sms(data.to, data.message)
    return NotificationResponse(
        success=success,
        message=f"SMS sent to {data.to}"
    )


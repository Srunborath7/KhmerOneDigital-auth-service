import logging

import httpx
from fastapi import HTTPException, status

from app.core.config import settings

logger = logging.getLogger(__name__)

EMAILJS_SEND_URL = "https://api.emailjs.com/api/v1.0/email/send"


async def _send_emailjs(template_id: str | None, template_params: dict, to_email: str) -> bool:
    """Send an email via EmailJS REST API using the given template ID."""
    if not (settings.EMAILJS_SERVICE_ID and template_id and settings.EMAILJS_PUBLIC_KEY):
        logger.warning("EmailJS is not configured; skipping email send for %s.", to_email)
        return False

    payload: dict = {
        "service_id": settings.EMAILJS_SERVICE_ID,
        "template_id": template_id,
        "user_id": settings.EMAILJS_PUBLIC_KEY,
        "template_params": template_params,
    }
    if settings.EMAILJS_PRIVATE_KEY:
        payload["accessToken"] = settings.EMAILJS_PRIVATE_KEY

    async with httpx.AsyncClient(timeout=10.0) as client:
        response = await client.post(EMAILJS_SEND_URL, json=payload)
        if response.is_error:
            logger.error("EmailJS failed (%s): %s", response.status_code, response.text)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to send email via EmailJS ({response.status_code}): {response.text}",
            )
    return True


async def send_otp_email(to_email: str, otp_code: str) -> bool:
    """Send an OTP verification email via EmailJS."""
    return await _send_emailjs(
        settings.EMAILJS_TEMPLATE_ID,
        {
            "to_email": to_email,
            "email": to_email,
            "otp_code": otp_code,
            "expires_in_minutes": settings.OTP_EXPIRE_MINUTES,
        },
        to_email,
    )


async def send_company_code_email(to_email: str, company_code: str, plan_name: str = "standard") -> bool:
    """Send the generated company_code to the user's email via EmailJS."""
    return await _send_emailjs(
        settings.EMAILJS_COMPANY_CODE_TEMPLATE_ID,
        {
            "to_email": to_email,
            "email": to_email,
            "company_code": company_code,
            "plan_name": plan_name,
        },
        to_email,
    )

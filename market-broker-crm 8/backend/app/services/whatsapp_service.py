"""
WhatsApp outbound messaging service.
Uses the official WhatsApp Business Platform API.
All messages require explicit approval before sending.
"""
import requests
from app.core.config import settings

WHATSAPP_API_BASE = f"https://graph.facebook.com/{settings.whatsapp_phone_number_id}/messages"
API_VERSION = "v21.0"


def send_text_message(to_phone: str, message: str, approved: bool = False) -> dict:
    """
    Send a text message via WhatsApp Business API.
    REQUIRES approved=True to actually send — safety guard.
    """
    if not approved:
        return {
            "status": "blocked",
            "reason": "Message not approved. Set approved=True after human review.",
            "preview": {"to": to_phone, "message": message[:100] + "..."}
        }

    if not settings.whatsapp_access_token or not settings.whatsapp_phone_number_id:
        return {"status": "error", "reason": "WhatsApp credentials not configured"}

    url = f"https://graph.facebook.com/{API_VERSION}/{settings.whatsapp_phone_number_id}/messages"
    headers = {
        "Authorization": f"Bearer {settings.whatsapp_access_token}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "recipient_type": "individual",
        "to": to_phone,
        "type": "text",
        "text": {"preview_url": False, "body": message}
    }

    try:
        r = requests.post(url, json=payload, headers=headers, timeout=10)
        r.raise_for_status()
        return {"status": "sent", "response": r.json()}
    except requests.RequestException as e:
        return {"status": "error", "reason": str(e)}


def send_template_message(to_phone: str, template_name: str, components: list = None, approved: bool = False) -> dict:
    """Send a pre-approved WhatsApp template message."""
    if not approved:
        return {"status": "blocked", "reason": "Template message requires approval"}

    url = f"https://graph.facebook.com/{API_VERSION}/{settings.whatsapp_phone_number_id}/messages"
    headers = {
        "Authorization": f"Bearer {settings.whatsapp_access_token}",
        "Content-Type": "application/json"
    }
    payload = {
        "messaging_product": "whatsapp",
        "to": to_phone,
        "type": "template",
        "template": {
            "name": template_name,
            "language": {"code": "en_US"},
            "components": components or []
        }
    }

    try:
        r = requests.post(url, json=payload, headers=headers, timeout=10)
        r.raise_for_status()
        return {"status": "sent", "response": r.json()}
    except requests.RequestException as e:
        return {"status": "error", "reason": str(e)}


def validate_phone_number(phone: str) -> str:
    """Normalize phone number to E.164 format."""
    digits = "".join(c for c in phone if c.isdigit())
    if not digits.startswith("1") and len(digits) == 10:
        digits = "1" + digits
    return "+" + digits

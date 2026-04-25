import hmac, hashlib, os
def verify_whatsapp_token(token: str) -> bool:
    return token == os.getenv("WHATSAPP_VERIFY_TOKEN", "")
def verify_signature(payload: bytes, signature: str, secret: str) -> bool:
    digest = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
    return hmac.compare_digest(digest, signature)

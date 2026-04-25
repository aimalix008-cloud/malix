#!/usr/bin/env python3
"""
Validate .env configuration before launch.
Run: python scripts/validate_env.py
"""
import os, sys, requests

# Try loading .env if python-dotenv is available
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

CHECKS = [
    # (key, required, description, validator_fn)
    ("OPENAI_API_KEY",          True,  "OpenAI API key",            lambda v: v.startswith("sk-")),
    ("DATABASE_URL",            True,  "PostgreSQL connection URL",  lambda v: "postgresql" in v),
    ("WHATSAPP_VERIFY_TOKEN",   True,  "WhatsApp verify token",      lambda v: len(v) >= 6),
    ("WHATSAPP_ACCESS_TOKEN",   False, "WhatsApp access token",      lambda v: len(v) > 10),
    ("WHATSAPP_PHONE_NUMBER_ID",False, "WhatsApp phone number ID",   lambda v: v.isdigit()),
    ("EBAY_CLIENT_ID",          False, "eBay client ID",             lambda v: len(v) > 5),
    ("EBAY_CLIENT_SECRET",      False, "eBay client secret",         lambda v: len(v) > 5),
    ("REDIS_URL",               False, "Redis connection URL",       lambda v: "redis" in v),
]

PASS = "✅"; FAIL = "❌"; WARN = "⚠️ "; SKIP = "○"

def check_openai(key: str) -> str:
    """Test OpenAI key with a minimal API call."""
    try:
        r = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
            json={"model": "gpt-4o-mini", "messages": [{"role": "user", "content": "hi"}], "max_tokens": 5},
            timeout=8
        )
        return "valid" if r.status_code == 200 else f"error {r.status_code}"
    except Exception as e:
        return f"timeout: {e}"

def check_db(url: str) -> str:
    """Test PostgreSQL connectivity."""
    try:
        import psycopg2
        conn = psycopg2.connect(url, connect_timeout=5)
        conn.close()
        return "connected"
    except Exception as e:
        return f"failed: {str(e)[:60]}"
    
def check_backend(url: str = "http://localhost:8000") -> str:
    try:
        r = requests.get(f"{url}/health", timeout=3)
        return "ok" if r.status_code == 200 else f"status {r.status_code}"
    except Exception:
        return "not reachable"


print()
print("=" * 55)
print("  MARKET BROKER CRM — ENVIRONMENT VALIDATOR")
print("=" * 55)
print()

results = []
for key, required, desc, validator in CHECKS:
    val = os.getenv(key, "")
    if not val:
        status = FAIL if required else SKIP
        note = "MISSING (required)" if required else "not set (optional)"
    else:
        try:
            ok = validator(val)
            status = PASS if ok else WARN
            note = f"format ok · {val[:6]}..." if ok else "format warning"
        except Exception as e:
            status = WARN
            note = str(e)
    results.append((status, key, desc, note))
    print(f"  {status}  {key:<35} {note}")

print()

# Live API checks
api_key = os.getenv("OPENAI_API_KEY", "")
db_url  = os.getenv("DATABASE_URL", "")

print("CONNECTIVITY CHECKS")
print("-" * 55)

if api_key.startswith("sk-"):
    result = check_openai(api_key)
    status = PASS if "valid" in result else WARN
    print(f"  {status}  OpenAI API                              {result}")
else:
    print(f"  {SKIP}  OpenAI API                              skipped (no key)")

if db_url:
    result = check_db(db_url)
    status = PASS if "connected" in result else FAIL
    print(f"  {status}  PostgreSQL                              {result}")
else:
    print(f"  {SKIP}  PostgreSQL                              skipped (no URL)")

backend = check_backend()
status = PASS if backend == "ok" else WARN
print(f"  {status}  Backend (localhost:8000)                 {backend}")

print()
failed = sum(1 for s, *_ in results if s == FAIL)
total = len(results)
print(f"  Result: {total - failed}/{total} checks passed")
print()

if failed:
    print("  Fix missing required keys in your .env file, then re-run.")
    sys.exit(1)
else:
    print("  Configuration looks good. Run: bash scripts/deploy.sh local")
    sys.exit(0)

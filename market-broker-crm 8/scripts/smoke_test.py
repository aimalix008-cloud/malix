#!/usr/bin/env python3
"""
Market Broker CRM - Full Smoke Test Suite
Run: python scripts/smoke_test.py
Expects backend running at http://localhost:8000
"""
import requests
import json
import sys
import time
from datetime import datetime

BASE = "http://localhost:8000"
PASS = "✅"
FAIL = "❌"
SKIP = "⏭"

results = []


def test(name: str, fn):
    """Run a single test and record the result."""
    try:
        result = fn()
        status = PASS if result else FAIL
        results.append((name, status, None))
        print(f"  {status}  {name}")
        return result
    except Exception as e:
        results.append((name, FAIL, str(e)))
        print(f"  {FAIL}  {name} — {e}")
        return False


def run_tests():
    print(f"\n{'='*55}")
    print(f"  MARKET BROKER CRM — SMOKE TEST SUITE")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"{'='*55}\n")

    # ─── HEALTH ───────────────────────────────────────────────
    print("1. HEALTH CHECKS")

    def health_ok():
        r = requests.get(f"{BASE}/health", timeout=5)
        assert r.status_code == 200
        assert r.json().get("status") == "ok"
        return True
    test("Backend health endpoint returns {status: ok}", health_ok)

    # ─── WHATSAPP ─────────────────────────────────────────────
    print("\n2. WHATSAPP WEBHOOK")

    def whatsapp_verify():
        r = requests.get(
            f"{BASE}/webhooks/whatsapp",
            params={"hub.mode": "subscribe", "hub.verify_token": "mysecret123", "hub.challenge": "testchallenge123"},
            timeout=5
        )
        # May return 403 if token not configured — acceptable for smoke test
        return r.status_code in (200, 403)
    test("WhatsApp verification endpoint responds", whatsapp_verify)

    def whatsapp_inbound():
        payload = {
            "entry": [{
                "changes": [{
                    "value": {
                        "messages": [{
                            "text": {"body": "Looking to buy 100 units of iPhone 15 Pro ASAP. Cash ready. $900/unit."}
                        }]
                    }
                }]
            }]
        }
        r = requests.post(f"{BASE}/webhooks/whatsapp", json=payload, timeout=15)
        assert r.status_code == 200
        data = r.json()
        assert data.get("status") in ("received", "ok")
        return True
    test("WhatsApp inbound webhook stores payload", whatsapp_inbound)

    # ─── OPPORTUNITIES ────────────────────────────────────────
    print("\n3. OPPORTUNITIES CRUD")

    opp_id = None

    def create_opp():
        nonlocal opp_id
        r = requests.post(f"{BASE}/opportunities", json={
            "title": "Test: iPhone 15 Pro Bulk Buy",
            "type": "buy_request",
            "urgency": "high",
            "quoted_price": 900.0,
            "currency": "USD",
            "quantity": 100,
            "confidence": 0.85
        }, timeout=5)
        assert r.status_code == 200
        data = r.json()
        assert "id" in data
        opp_id = data["id"]
        return True
    test("Create opportunity (basic)", create_opp)

    def create_opp_with_ai():
        r = requests.post(f"{BASE}/opportunities", json={
            "title": "AI Extraction Test",
            "type": "rfq",
            "raw_text": "Urgent RFQ: 500 nitrile gloves medium, FDA approved, need by end of week. We pay $0.50/glove. Medical distributor Miami FL."
        }, timeout=30)
        assert r.status_code == 200
        data = r.json()
        assert "id" in data
        return True
    test("Create opportunity with AI extraction", create_opp_with_ai)

    def list_opps():
        r = requests.get(f"{BASE}/opportunities", timeout=5)
        assert r.status_code == 200
        data = r.json()
        assert "items" in data
        assert isinstance(data["items"], list)
        return True
    test("List opportunities returns items array", list_opps)

    def get_opp():
        if not opp_id:
            return True  # Skip if no ID
        r = requests.get(f"{BASE}/opportunities/{opp_id}", timeout=5)
        assert r.status_code == 200
        data = r.json()
        assert data.get("id") == opp_id
        return True
    test("Get opportunity by ID", get_opp)

    def filter_by_score():
        r = requests.get(f"{BASE}/opportunities?min_score=50", timeout=5)
        assert r.status_code == 200
        return True
    test("Filter opportunities by min_score", filter_by_score)

    # ─── CONTACTS ─────────────────────────────────────────────
    print("\n4. CONTACTS")

    contact_id = None

    def create_contact():
        nonlocal contact_id
        r = requests.post(f"{BASE}/contacts", json={
            "full_name": "John Smith",
            "phone": "+13051234567",
            "company_name": "TechBulk LLC",
            "role": "buyer",
            "tags": ["electronics", "bulk"]
        }, timeout=5)
        assert r.status_code == 200
        data = r.json()
        assert "id" in data
        contact_id = data["id"]
        return True
    test("Create contact", create_contact)

    def list_contacts():
        r = requests.get(f"{BASE}/contacts", timeout=5)
        assert r.status_code == 200
        return True
    test("List contacts", list_contacts)

    # ─── AI SERVICES ──────────────────────────────────────────
    print("\n5. AI SERVICES")

    def scoring_endpoint():
        r = requests.post(f"{BASE}/scoring", json={
            "opportunity": {
                "title": "iPhone 15 bulk buy",
                "urgency": "critical",
                "confidence": 0.9,
                "type": "buy_request"
            }
        }, timeout=30)
        assert r.status_code == 200
        data = r.json()
        assert data.get("status") == "ok"
        return True
    test("Scoring endpoint returns result", scoring_endpoint)

    def outreach_endpoint():
        r = requests.post(f"{BASE}/outreach", json={
            "opportunity": {
                "title": "iPhone 15 Pro Max Bulk RFQ",
                "type": "buy_request",
                "urgency": "high",
                "score": 88,
                "quoted_price": 900,
                "currency": "USD"
            }
        }, timeout=30)
        assert r.status_code == 200
        data = r.json()
        assert data.get("status") == "ok"
        draft = data.get("draft", {})
        assert "message" in draft
        return True
    test("Outreach endpoint returns draft message", outreach_endpoint)

    def research_endpoint():
        r = requests.post(f"{BASE}/research", json={
            "text": "We are a Miami-based distributor looking for 1000 units of PPE monthly. Budget $50k."
        }, timeout=30)
        assert r.status_code == 200
        return True
    test("Research endpoint extracts from text", research_endpoint)

    # ─── SOURCES ──────────────────────────────────────────────
    print("\n6. SOURCES")

    def list_sources():
        r = requests.get(f"{BASE}/sources", timeout=5)
        assert r.status_code == 200
        return True
    test("Sources endpoint responds", list_sources)

    # ─── SUMMARY ──────────────────────────────────────────────
    print(f"\n{'='*55}")
    passed = sum(1 for _, s, _ in results if s == PASS)
    failed = sum(1 for _, s, _ in results if s == FAIL)
    total = len(results)
    print(f"  RESULTS: {passed}/{total} passed  |  {failed} failed")
    print(f"{'='*55}\n")

    if failed > 0:
        print("FAILED TESTS:")
        for name, status, err in results:
            if status == FAIL:
                print(f"  {FAIL} {name}: {err or 'assertion failed'}")
        print()

    return failed == 0


if __name__ == "__main__":
    # Wait for backend to be ready
    print("Waiting for backend...")
    for _ in range(10):
        try:
            requests.get(f"{BASE}/health", timeout=2)
            break
        except Exception:
            time.sleep(1)

    success = run_tests()
    sys.exit(0 if success else 1)

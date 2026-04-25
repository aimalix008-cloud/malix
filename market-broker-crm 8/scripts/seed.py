#!/usr/bin/env python3
"""
Seed the database with realistic sample data for development/demo.
Run: python scripts/seed.py
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from app.db.session import SessionLocal
from app.db.models import Base, Organization, User, Contact, Source, SourceEvent, Opportunity, Alert
from app.db.session import engine
import uuid

Base.metadata.create_all(bind=engine)
db = SessionLocal()

print("Seeding Market Broker CRM with sample data...")

# Organization
org = Organization(id=str(uuid.uuid4()), name="Demo Brokerage LLC")
db.add(org)
db.commit()

# Users
user = User(id=str(uuid.uuid4()), organization_id=org.id, full_name="Admin User", email="admin@demo.com", role="admin")
db.add(user)
db.commit()

# Contacts
contacts_data = [
    ("Marcus Rivera",  "+13051234567", "marcus@techbulk.com",  "TechBulk LLC",       "buyer",  ["electronics", "bulk"]),
    ("Sandra Mills",   "+13059876543", None,                   None,                 "seller", ["ppe", "medical"]),
    ("David Chen",     "+13051112222", "d.chen@medco.com",     "MedCo Distributors", "buyer",  ["medical", "bulk"]),
    ("Elena Vasquez",  "+13053334444", None,                   "SurplusMax",         "seller", ["electronics", "surplus"]),
    ("James Okafor",   "+13055556666", "j@logisticsplus.com",  "Logistics Plus",     "broker", ["logistics", "broker"]),
]
for name, phone, email, company, role, tags in contacts_data:
    c = Contact(id=str(uuid.uuid4()), organization_id=org.id, full_name=name, phone=phone, email=email, company_name=company, role=role, tags=tags, consent_status="opted_in")
    db.add(c)
db.commit()

# Sources
sources_data = [
    ("whatsapp",    "WhatsApp Business",      "https://business.whatsapp.com"),
    ("marketplace", "eBay Browse API",        "https://api.ebay.com/buy/browse/v1/"),
    ("regulatory",  "FDA Shortage Database",  "https://api.fda.gov/drug/shortages.json"),
    ("social",      "Facebook Marketplace",   "https://facebook.com/marketplace"),
]
source_objs = []
for src_type, src_name, src_url in sources_data:
    s = Source(id=str(uuid.uuid4()), organization_id=org.id, source_type=src_type, source_name=src_name, source_url=src_url)
    db.add(s); source_objs.append(s)
db.commit()

wa_source = source_objs[0]
eb_source = source_objs[1]
fda_source = source_objs[2]

# Sample SourceEvents
events_data = [
    (wa_source.id, "whatsapp", "WhatsApp Business", "Looking to buy 200 iPhone 15 Pro Max 256GB ASAP. Cash ready. Need this week. Paying $900/unit. Marcus - TechBulk"),
    (wa_source.id, "whatsapp", "WhatsApp Business", "SELLING: 500 3M 8210 N95 masks, sealed, $2/ea. Miami local pickup or shipping. Text Sandra."),
    (eb_source.id, "marketplace", "eBay Browse API", "RTX 4090 GPU price surge detected. Current listings $4,200-$4,800 vs $1,600 baseline 30 days ago."),
    (fda_source.id, "regulatory", "FDA Shortage Database", "FDA shortage alert: Amoxicillin 500mg. 3 manufacturers backordered. National shortage declared."),
]
for src_id, src_type, src_name, raw_text in events_data:
    e = SourceEvent(id=str(uuid.uuid4()), source_id=src_id, source_type=src_type, source_name=src_name, raw_text=raw_text, status="processed")
    db.add(e)
db.commit()

# Opportunities
opps_data = [
    ("buy_request",  "iPhone 15 Pro Max — 200 units URGENT",           "critical", 0.95, 900.0,  200, 93, "High-value bulk buy with cash-ready buyer and tight deadline. Strong deal spread possible."),
    ("sell_offer",   "N95 Masks 3M 8210 — 500 units @ $2/ea",          "medium",   0.88, 2.0,    500, 79, "Below-market pricing on verifiable sealed inventory. Strong flip potential."),
    ("price_surge",  "RTX 4090 GPU — 3x Price Spike Detected",         "high",     0.91, 4500.0, None,87, "eBay listings 3x above 30-day baseline. Factory shortage from Asia confirmed."),
    ("shortage",     "FDA Shortage Alert — Amoxicillin 500mg",         "high",     0.95, None,   None,74, "Official FDA shortage declared. 3 national manufacturers backordered."),
    ("rfq",          "Nitrile Gloves — 50,000 units Medical Grade RFQ","high",     0.87, 0.50,   50000,82,"Medical distributor with PO ready. Paying 3x normal for confirmed stock."),
    ("buy_request",  "Industrial Pumps — 20 units, HVAC Grade",        "medium",   0.72, 1200.0, 20,  68, "Specific specs, moderate urgency. Good fit if supplier found quickly."),
    ("sell_offer",   "Surgical Masks ASTM Level 2 — 100k units",       "low",      0.80, 0.12,   100000,61,"Large lot, low urgency, good pricing. Source appears legitimate."),
]
for opp_type, title, urgency, confidence, price, qty, score, reason in opps_data:
    o = Opportunity(
        id=str(uuid.uuid4()), organization_id=org.id, type=opp_type, title=title,
        urgency=urgency, confidence=confidence, quoted_price=price, currency="USD",
        quantity=qty, score=score, score_reason=reason, status="new", needs_review=False
    )
    db.add(o)
db.commit()

# Alerts
opps_in_db = db.query(Opportunity).filter(Opportunity.score >= 85).all()
for o in opps_in_db:
    a = Alert(id=str(uuid.uuid4()), organization_id=org.id, opportunity_id=o.id, alert_type="hot_lead", title=f"🔥 Hot Lead: {o.title[:50]}", body=f"Score {o.score}/100. Urgency: {o.urgency}.", severity="high", status="unread")
    db.add(a)

surge_opp = db.query(Opportunity).filter(Opportunity.type == "price_surge").first()
if surge_opp:
    a = Alert(id=str(uuid.uuid4()), organization_id=org.id, opportunity_id=surge_opp.id, alert_type="price_surge", title="⚡ Price Surge: RTX 4090 — 3x spike", body="eBay listings at $4,500+ vs $1,600 baseline.", severity="critical", status="unread")
    db.add(a)

db.commit()
db.close()

print()
print("Seed complete:")
print(f"  • 1 organization")
print(f"  • 1 admin user")
print(f"  • {len(contacts_data)} contacts")
print(f"  • {len(sources_data)} sources")
print(f"  • {len(events_data)} source events")
print(f"  • {len(opps_data)} opportunities (scores {min(o[7] for o in opps_data)}–{max(o[7] for o in opps_data)})")
print(f"  • Alerts for hot leads and surges")
print()
print("Run the app:  uvicorn app.main:app --reload --port 8000")

"""
Source connectors:
  - FDA drug shortage data (official OpenFDA API)
  - eBay price surge detection
  - Public source text normalization
"""
import requests
import json
from datetime import datetime, timedelta
from app.db.session import SessionLocal
from app.db.models import Source, SourceEvent, Opportunity
from app.services.openai_client import extract_opportunity, rank_opportunity
from app.services.alert_service import check_opportunity_for_alerts
import uuid

# ─── FDA SHORTAGE CONNECTOR ────────────────────────────────────────────────

FDA_DRUG_SHORTAGE_URL = "https://api.fda.gov/drug/shortages.json"


def fetch_fda_shortages(limit: int = 20) -> list[dict]:
    """
    Pull current drug shortages from OpenFDA.
    Returns normalized shortage records.
    """
    try:
        params = {
            "limit": limit,
            "sort": "initial_posting_date:desc",
        }
        r = requests.get(FDA_DRUG_SHORTAGE_URL, params=params, timeout=15)
        r.raise_for_status()
        results = r.json().get("results", [])
        return [
            {
                "product": item.get("generic_name", "Unknown"),
                "brand": item.get("proprietary_name"),
                "shortage_reason": item.get("shortage_reason", {}).get("shortage_reason_text"),
                "status": item.get("status"),
                "availability": item.get("availability"),
                "initial_date": item.get("initial_posting_date"),
                "source": "FDA Drug Shortages Database",
                "source_url": "https://www.accessdata.fda.gov/scripts/drugshortages/",
                "type": "shortage",
            }
            for item in results
        ]
    except requests.RequestException as e:
        return [{"error": str(e), "source": "FDA"}]


def ingest_fda_shortages() -> dict:
    """Fetch FDA shortages and create CRM opportunity records."""
    shortages = fetch_fda_shortages(limit=10)
    db = SessionLocal()
    created = 0
    try:
        source = db.query(Source).filter(Source.source_name == "FDA Shortage Database").first()
        if not source:
            source = Source(
                id=str(uuid.uuid4()),
                source_type="regulatory",
                source_name="FDA Shortage Database",
                source_url="https://api.fda.gov/drug/shortages.json"
            )
            db.add(source)
            db.commit()
            db.refresh(source)

        for shortage in shortages:
            if "error" in shortage:
                continue

            # Check if already ingested
            existing = db.query(SourceEvent).filter(
                SourceEvent.source_id == source.id,
                SourceEvent.raw_json.contains({"product": shortage["product"]})
            ).first()
            if existing:
                continue

            event = SourceEvent(
                id=str(uuid.uuid4()),
                source_id=source.id,
                source_type="regulatory",
                source_name="FDA Shortage Database",
                source_url=shortage.get("source_url"),
                raw_json=shortage,
                raw_text=f"FDA Shortage: {shortage['product']}. Status: {shortage.get('status')}. Reason: {shortage.get('shortage_reason', 'N/A')}",
                status="new"
            )
            db.add(event)

            opp = Opportunity(
                id=str(uuid.uuid4()),
                type="shortage",
                title=f"FDA Shortage Alert — {shortage['product']}",
                urgency="high",
                confidence=0.95,
                score=74,
                score_reason=f"Official FDA shortage. Status: {shortage.get('status')}. Reason: {shortage.get('shortage_reason', 'N/A')}",
                status="new",
                needs_review=False,
            )
            db.add(opp)
            db.commit()
            check_opportunity_for_alerts({"id": opp.id, "score": 74, "title": opp.title, "urgency": "high", "type": "shortage"})
            created += 1

        return {"ingested": created, "total_fetched": len(shortages)}
    finally:
        db.close()


# ─── EBAY PRICE SURGE CONNECTOR ───────────────────────────────────────────

def ingest_ebay_surges(keywords: list[str], baseline_prices: dict) -> dict:
    """
    Scan eBay for price surges on a list of keywords.
    baseline_prices: {"keyword": expected_normal_price}
    """
    from app.services.ebay_service import ebay_service
    db = SessionLocal()
    created = 0
    try:
        source = db.query(Source).filter(Source.source_name == "eBay Browse API").first()
        if not source:
            source = Source(
                id=str(uuid.uuid4()),
                source_type="marketplace",
                source_name="eBay Browse API",
                source_url="https://api.ebay.com/buy/browse/v1/"
            )
            db.add(source)
            db.commit()
            db.refresh(source)

        for keyword in keywords:
            baseline = baseline_prices.get(keyword, 0)
            if not baseline:
                continue
            surges = ebay_service.detect_price_surge(keyword, baseline, threshold=2.0)
            for surge in surges[:3]:  # Top 3 per keyword
                raw_text = f"eBay price surge: {surge['title']}. Current: ${surge['price']}. Baseline: ${surge['baseline']}. {surge['multiplier']}x normal price."
                event = SourceEvent(
                    id=str(uuid.uuid4()),
                    source_id=source.id,
                    source_type="marketplace",
                    source_name="eBay Browse API",
                    source_url=surge.get("url"),
                    raw_json=surge,
                    raw_text=raw_text,
                    status="new"
                )
                db.add(event)
                opp = Opportunity(
                    id=str(uuid.uuid4()),
                    type="price_surge",
                    title=f"{keyword} — {surge['multiplier']}x price surge on eBay",
                    urgency="high",
                    confidence=0.88,
                    quoted_price=surge["price"],
                    currency="USD",
                    score=82,
                    score_reason=f"eBay surge detected. Current ${surge['price']} vs baseline ${surge['baseline']} ({surge['multiplier']}x).",
                    status="new",
                    needs_review=False,
                )
                db.add(opp)
                db.commit()
                check_opportunity_for_alerts({"id": opp.id, "score": 82, "title": opp.title, "urgency": "high", "type": "price_surge"})
                created += 1

        return {"ingested": created}
    finally:
        db.close()


# ─── GENERIC SOURCE INGEST ─────────────────────────────────────────────────

def ingest_raw_source(
    source_type: str,
    source_name: str,
    raw_text: str = "",
    raw_json: dict = None,
    source_url: str = None,
    external_id: str = None,
    auto_extract: bool = True,
) -> dict:
    """
    Generic ingestion: stores raw source event and optionally
    triggers AI extraction to create an Opportunity record.
    """
    db = SessionLocal()
    try:
        source = db.query(Source).filter(
            Source.source_type == source_type,
            Source.source_name == source_name
        ).first()
        if not source:
            source = Source(
                id=str(uuid.uuid4()),
                source_type=source_type,
                source_name=source_name,
                source_url=source_url
            )
            db.add(source)
            db.commit()
            db.refresh(source)

        event = SourceEvent(
            id=str(uuid.uuid4()),
            source_id=source.id,
            source_type=source_type,
            source_name=source_name,
            source_url=source_url,
            external_id=external_id,
            raw_text=raw_text,
            raw_json=raw_json or {},
            event_time=datetime.utcnow(),
            status="new"
        )
        db.add(event)
        db.commit()
        db.refresh(event)

        result = {"event_id": event.id, "opportunity_id": None}

        if auto_extract and raw_text:
            extracted = extract_opportunity(raw_text)
            scored = rank_opportunity(extracted)

            opp = Opportunity(
                id=str(uuid.uuid4()),
                source_event_id=event.id,
                type=extracted.get("opportunity_type", "rfq"),
                title=f"{extracted.get('product', {}).get('name', 'Unknown')} — {extracted.get('opportunity_type', 'opportunity')}",
                urgency=extracted.get("urgency", "unknown"),
                confidence=extracted.get("confidence", 0.0),
                score=scored.get("overall_score", 0),
                score_reason=scored.get("reason"),
                needs_review=extracted.get("needs_review", True),
                status="new",
            )
            db.add(opp)
            db.commit()
            check_opportunity_for_alerts({
                "id": opp.id, "score": opp.score,
                "title": opp.title, "urgency": opp.urgency, "type": opp.type
            })
            result["opportunity_id"] = opp.id
            event.status = "processed"
            db.commit()

        return result
    finally:
        db.close()

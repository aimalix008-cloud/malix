"""
Alert service: creates system alerts for price surges, shortages,
high-score opportunities, and match events.
"""
from app.db.session import SessionLocal
from app.db.models import Alert, Opportunity
import uuid


ALERT_THRESHOLDS = {
    "price_surge_multiplier": 2.0,   # 2x price = surge alert
    "hot_score_threshold": 85,        # Score >= 85 = hot lead alert
    "shortage_keywords": ["shortage", "out of stock", "backordered", "supply crunch", "limited supply"],
}


def create_alert(opportunity_id: str, alert_type: str, title: str, body: str, severity: str = "info") -> str:
    """Create a new alert record."""
    db = SessionLocal()
    try:
        alert = Alert(
            id=str(uuid.uuid4()),
            opportunity_id=opportunity_id,
            alert_type=alert_type,
            title=title,
            body=body,
            severity=severity,
            status="unread"
        )
        db.add(alert)
        db.commit()
        return alert.id
    finally:
        db.close()


def check_opportunity_for_alerts(opportunity: dict) -> list[str]:
    """Analyze an opportunity dict and create any triggered alerts. Returns list of alert IDs."""
    alerts_created = []
    opp_id = opportunity.get("id")
    if not opp_id:
        return []

    # Hot lead alert
    if opportunity.get("score", 0) >= ALERT_THRESHOLDS["hot_score_threshold"]:
        aid = create_alert(
            opportunity_id=opp_id,
            alert_type="hot_lead",
            title=f"🔥 Hot Lead: {opportunity.get('title', 'Unknown')}",
            body=f"Score {opportunity.get('score')}/100. Urgency: {opportunity.get('urgency')}. Action: {opportunity.get('recommended_action', 'review')}",
            severity="high"
        )
        alerts_created.append(aid)

    # Price surge detection
    if opportunity.get("type") == "price_surge":
        aid = create_alert(
            opportunity_id=opp_id,
            alert_type="price_surge",
            title=f"⚡ Price Surge Detected: {opportunity.get('title', 'Unknown')}",
            body=f"Significant price movement detected. Current: ${opportunity.get('quoted_price', 'N/A')}",
            severity="critical"
        )
        alerts_created.append(aid)

    # Shortage signal
    title_lower = (opportunity.get("title") or "").lower()
    if any(kw in title_lower for kw in ALERT_THRESHOLDS["shortage_keywords"]):
        aid = create_alert(
            opportunity_id=opp_id,
            alert_type="shortage",
            title=f"⚠ Shortage Signal: {opportunity.get('title', 'Unknown')}",
            body="Supply shortage keywords detected in opportunity source.",
            severity="high"
        )
        alerts_created.append(aid)

    return alerts_created


def get_unread_alerts(limit: int = 50) -> list[dict]:
    """Fetch unread alerts ordered by severity and recency."""
    db = SessionLocal()
    try:
        alerts = db.query(Alert).filter(Alert.status == "unread").order_by(Alert.created_at.desc()).limit(limit).all()
        return [
            {
                "id": a.id,
                "alert_type": a.alert_type,
                "title": a.title,
                "body": a.body,
                "severity": a.severity,
                "opportunity_id": a.opportunity_id,
                "created_at": a.created_at.isoformat() if a.created_at else None,
            }
            for a in alerts
        ]
    finally:
        db.close()


def mark_alert_read(alert_id: str) -> bool:
    """Mark an alert as read."""
    db = SessionLocal()
    try:
        alert = db.query(Alert).filter(Alert.id == alert_id).first()
        if alert:
            alert.status = "read"
            db.commit()
            return True
        return False
    finally:
        db.close()

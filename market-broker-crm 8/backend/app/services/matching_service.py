"""
Matching engine: pairs buyer opportunities with seller opportunities.
Uses product overlap, quantity fit, price spread, urgency, and location.
"""
from app.db.session import SessionLocal
from app.db.models import Opportunity, Match
from typing import Optional
import uuid


def compute_match_score(buyer: dict, seller: dict) -> tuple[int, str]:
    """Compute match strength between a buyer and seller opportunity."""
    score = 0
    reasons = []

    # Product name overlap
    b_product = (buyer.get("title") or "").lower()
    s_product = (seller.get("title") or "").lower()
    common_words = set(b_product.split()) & set(s_product.split()) - {"the", "a", "an", "for", "of"}
    if len(common_words) >= 2:
        score += 40
        reasons.append(f"product overlap: {', '.join(list(common_words)[:3])}")
    elif len(common_words) == 1:
        score += 20
        reasons.append("partial product match")

    # Price spread (seller price < buyer price = deal room)
    b_price = buyer.get("quoted_price") or 0
    s_price = seller.get("quoted_price") or 0
    if b_price and s_price and s_price < b_price:
        spread_pct = (b_price - s_price) / b_price
        if spread_pct >= 0.2:
            score += 30
            reasons.append(f"{round(spread_pct * 100)}% price spread")
        elif spread_pct > 0:
            score += 15
            reasons.append("positive price spread")

    # Urgency alignment
    urgency_map = {"critical": 4, "high": 3, "medium": 2, "low": 1, "unknown": 0}
    if urgency_map.get(buyer.get("urgency"), 0) >= 2:
        score += 15
        reasons.append("urgent buyer")

    # Status both new/active
    if buyer.get("status") == "new" and seller.get("status") == "new":
        score += 15
        reasons.append("both active")

    reason = "Match based on: " + (", ".join(reasons) if reasons else "general overlap")
    return min(100, score), reason


def match_all_opportunities():
    """Find and store matches between all active buy and sell opportunities."""
    db = SessionLocal()
    try:
        buyers = db.query(Opportunity).filter(Opportunity.type == "buy_request", Opportunity.status == "new").all()
        sellers = db.query(Opportunity).filter(Opportunity.type == "sell_offer", Opportunity.status == "new").all()

        created = 0
        for buyer in buyers:
            buyer_dict = {
                "title": buyer.title, "quoted_price": float(buyer.quoted_price or 0),
                "urgency": buyer.urgency, "status": buyer.status
            }
            for seller in sellers:
                if buyer.id == seller.id:
                    continue
                # Skip if match already exists
                existing = db.query(Match).filter(
                    Match.opportunity_id == buyer.id,
                    Match.counterpart_opportunity_id == seller.id
                ).first()
                if existing:
                    continue

                seller_dict = {
                    "title": seller.title, "quoted_price": float(seller.quoted_price or 0),
                    "urgency": seller.urgency, "status": seller.status
                }
                strength, reason = compute_match_score(buyer_dict, seller_dict)

                if strength >= 30:  # Only save meaningful matches
                    match = Match(
                        id=str(uuid.uuid4()),
                        opportunity_id=buyer.id,
                        counterpart_opportunity_id=seller.id,
                        match_strength=strength,
                        match_reason=reason,
                        status="pending"
                    )
                    db.add(match)
                    created += 1

        db.commit()
        return {"matches_created": created}
    finally:
        db.close()


def get_matches_for_opportunity(opportunity_id: str) -> list[dict]:
    """Get all matches for a specific opportunity."""
    db = SessionLocal()
    try:
        matches = db.query(Match).filter(
            (Match.opportunity_id == opportunity_id) |
            (Match.counterpart_opportunity_id == opportunity_id)
        ).order_by(Match.match_strength.desc()).limit(10).all()

        result = []
        for m in matches:
            counterpart_id = m.counterpart_opportunity_id if m.opportunity_id == opportunity_id else m.opportunity_id
            counterpart = db.query(Opportunity).filter(Opportunity.id == counterpart_id).first()
            if counterpart:
                result.append({
                    "match_id": m.id,
                    "match_strength": m.match_strength,
                    "match_reason": m.match_reason,
                    "counterpart": {
                        "id": counterpart.id,
                        "title": counterpart.title,
                        "type": counterpart.type,
                        "score": counterpart.score,
                        "urgency": counterpart.urgency,
                        "quoted_price": float(counterpart.quoted_price) if counterpart.quoted_price else None,
                    }
                })
        return result
    finally:
        db.close()

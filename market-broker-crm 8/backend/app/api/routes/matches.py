from fastapi import APIRouter, HTTPException
from app.db.session import SessionLocal
from app.db.models import Match, Opportunity
from app.services.matching_service import match_all_opportunities, get_matches_for_opportunity

router = APIRouter()

@router.get("")
async def list_matches(status: str = None):
    db = SessionLocal()
    try:
        q = db.query(Match)
        if status:
            q = q.filter(Match.status == status)
        items = q.order_by(Match.match_strength.desc()).limit(100).all()
        return {"items": [
            {"id": m.id, "opportunity_id": m.opportunity_id,
             "counterpart_opportunity_id": m.counterpart_opportunity_id,
             "match_strength": m.match_strength, "match_reason": m.match_reason,
             "status": m.status,
             "created_at": m.created_at.isoformat() if m.created_at else None}
            for m in items
        ]}
    finally:
        db.close()

@router.post("/run")
async def run_matching():
    result = match_all_opportunities()
    return {"status": "ok", **result}

@router.get("/{opportunity_id}")
async def matches_for_opportunity(opportunity_id: str):
    matches = get_matches_for_opportunity(opportunity_id)
    return {"items": matches, "total": len(matches)}

@router.patch("/{match_id}/status")
async def update_match_status(match_id: str, body: dict):
    db = SessionLocal()
    try:
        m = db.query(Match).filter(Match.id == match_id).first()
        if not m:
            raise HTTPException(status_code=404, detail="Match not found")
        m.status = body.get("status", m.status)
        db.commit()
        return {"status": "updated"}
    finally:
        db.close()

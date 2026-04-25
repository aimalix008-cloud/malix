from fastapi import APIRouter, HTTPException
from app.db.session import SessionLocal
from app.db.models import Alert
from app.services.alert_service import mark_alert_read, get_unread_alerts

router = APIRouter()

@router.get("")
async def list_alerts(status: str = None, limit: int = 50):
    db = SessionLocal()
    try:
        q = db.query(Alert)
        if status:
            q = q.filter(Alert.status == status)
        items = q.order_by(Alert.created_at.desc()).limit(limit).all()
        return {"items": [
            {"id": a.id, "alert_type": a.alert_type, "title": a.title,
             "body": a.body, "severity": a.severity, "status": a.status,
             "opportunity_id": a.opportunity_id,
             "created_at": a.created_at.isoformat() if a.created_at else None}
            for a in items
        ], "total": len(items)}
    finally:
        db.close()

@router.get("/unread")
async def unread_alerts():
    return {"items": get_unread_alerts(limit=30)}

@router.patch("/{alert_id}/read")
async def read_alert(alert_id: str):
    ok = mark_alert_read(alert_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Alert not found")
    return {"status": "read"}

@router.patch("/read-all")
async def read_all_alerts():
    db = SessionLocal()
    try:
        db.query(Alert).filter(Alert.status == "unread").update({"status": "read"})
        db.commit()
        return {"status": "ok"}
    finally:
        db.close()

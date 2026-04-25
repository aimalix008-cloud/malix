from fastapi import APIRouter
from app.services.openai_client import draft_outreach
router = APIRouter()
@router.post("")
async def draft_outreach_route(body: dict):
    opportunity = body.get("opportunity", {})
    result = draft_outreach(opportunity)
    return {"status": "ok", "draft": result}

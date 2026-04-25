from fastapi import APIRouter
from app.services.openai_client import rank_opportunity
router = APIRouter()
@router.post("")
async def recalculate_score(body: dict):
    opportunity = body.get("opportunity", {})
    result = rank_opportunity(opportunity)
    return {"status": "ok", "result": result}

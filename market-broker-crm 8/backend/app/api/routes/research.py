from fastapi import APIRouter
from app.services.openai_client import extract_opportunity
router = APIRouter()
@router.post("")
async def research_contact(body: dict):
    text = body.get("text", "")
    if text:
        result = extract_opportunity(text)
        return {"status": "ok", "result": result}
    return {"status": "ok", "result": {}}

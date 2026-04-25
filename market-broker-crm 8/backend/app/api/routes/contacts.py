from fastapi import APIRouter, HTTPException
from app.db.session import SessionLocal
from app.db.models import Contact
from app.services.openai_client import extract_opportunity
from pydantic import BaseModel
from typing import Optional
import uuid

router = APIRouter()

class CreateContactRequest(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    whatsapp_id: Optional[str] = None
    email: Optional[str] = None
    company_name: Optional[str] = None
    role: Optional[str] = None
    tags: Optional[list] = []
    raw_bio: Optional[str] = None

@router.get("")
async def list_contacts(role: Optional[str] = None):
    db = SessionLocal()
    try:
        q = db.query(Contact)
        if role:
            q = q.filter(Contact.role == role)
        items = q.order_by(Contact.created_at.desc()).limit(200).all()
        return {"items": [{"id": c.id, "full_name": c.full_name, "phone": c.phone, "email": c.email, "company_name": c.company_name, "role": c.role, "tags": c.tags, "consent_status": c.consent_status} for c in items]}
    finally:
        db.close()

@router.post("")
async def create_contact(body: CreateContactRequest):
    db = SessionLocal()
    try:
        enriched = {}
        if body.raw_bio:
            enriched = extract_opportunity(body.raw_bio)
        contact = Contact(id=str(uuid.uuid4()), full_name=body.full_name or enriched.get("contact", {}).get("full_name"), phone=body.phone, email=body.email, company_name=body.company_name, role=body.role, tags=body.tags or [], whatsapp_id=body.whatsapp_id, consent_status="unknown")
        db.add(contact)
        db.commit()
        db.refresh(contact)
        return {"id": contact.id, "status": "created"}
    finally:
        db.close()

@router.get("/{contact_id}")
async def get_contact(contact_id: str):
    db = SessionLocal()
    try:
        c = db.query(Contact).filter(Contact.id == contact_id).first()
        if not c:
            raise HTTPException(status_code=404, detail="Contact not found")
        return {"id": c.id, "full_name": c.full_name, "phone": c.phone, "email": c.email, "company_name": c.company_name, "role": c.role, "tags": c.tags, "consent_status": c.consent_status}
    finally:
        db.close()

@router.delete("/{contact_id}")
async def delete_contact(contact_id: str):
    db = SessionLocal()
    try:
        c = db.query(Contact).filter(Contact.id == contact_id).first()
        if not c:
            raise HTTPException(status_code=404, detail="Contact not found")
        db.delete(c)
        db.commit()
        return {"status": "deleted"}
    finally:
        db.close()

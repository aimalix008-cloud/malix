from sqlalchemy.orm import DeclarativeBase, relationship
from sqlalchemy import (
    Column, String, Integer, DateTime, Boolean, JSON, ForeignKey,
    Numeric, Text, Float
)
from sqlalchemy.sql import func
import uuid


class Base(DeclarativeBase):
    pass


def uuid_str():
    return str(uuid.uuid4())


class Organization(Base):
    __tablename__ = "organizations"
    id = Column(String, primary_key=True, default=uuid_str)
    name = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class User(Base):
    __tablename__ = "users"
    id = Column(String, primary_key=True, default=uuid_str)
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=True)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=True)
    role = Column(String, nullable=False, default="user")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Contact(Base):
    __tablename__ = "contacts"
    id = Column(String, primary_key=True, default=uuid_str)
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=True)
    full_name = Column(String, nullable=True)
    phone = Column(String, nullable=True)
    whatsapp_id = Column(String, nullable=True)
    email = Column(String, nullable=True)
    company_name = Column(String, nullable=True)
    role = Column(String, nullable=True)
    tags = Column(JSON, default=list)
    consent_status = Column(String, default="unknown")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Source(Base):
    __tablename__ = "sources"
    id = Column(String, primary_key=True, default=uuid_str)
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=True)
    source_type = Column(String, nullable=False)
    source_name = Column(String, nullable=False)
    source_url = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class SourceEvent(Base):
    __tablename__ = "source_events"
    id = Column(String, primary_key=True, default=uuid_str)
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=True)
    source_id = Column(String, ForeignKey("sources.id"), nullable=True)
    external_id = Column(String, nullable=True)
    raw_text = Column(Text, nullable=True)
    raw_json = Column(JSON, nullable=True)
    event_time = Column(DateTime(timezone=True), nullable=True)
    ingested_at = Column(DateTime(timezone=True), server_default=func.now())
    status = Column(String, default="new")


class Product(Base):
    __tablename__ = "products"
    id = Column(String, primary_key=True, default=uuid_str)
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=True)
    canonical_name = Column(String, nullable=False)
    aliases = Column(JSON, default=list)
    brand = Column(String, nullable=True)
    model = Column(String, nullable=True)
    category = Column(String, nullable=True)
    specs = Column(JSON, default=dict)
    condition = Column(String, nullable=True)
    unit = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Opportunity(Base):
    __tablename__ = "opportunities"
    id = Column(String, primary_key=True, default=uuid_str)
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=True)
    source_event_id = Column(String, ForeignKey("source_events.id"), nullable=True)
    contact_id = Column(String, ForeignKey("contacts.id"), nullable=True)
    product_id = Column(String, ForeignKey("products.id"), nullable=True)
    type = Column(String, nullable=False)
    title = Column(String, nullable=False)
    quantity = Column(Numeric, nullable=True)
    currency = Column(String, nullable=True)
    quoted_price = Column(Numeric, nullable=True)
    target_price = Column(Numeric, nullable=True)
    urgency = Column(String, default="unknown")
    confidence = Column(Float, default=0.0)
    score = Column(Integer, default=0)
    score_reason = Column(Text, nullable=True)
    status = Column(String, default="new")
    needs_review = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Match(Base):
    __tablename__ = "matches"
    id = Column(String, primary_key=True, default=uuid_str)
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=True)
    opportunity_id = Column(String, ForeignKey("opportunities.id"), nullable=False)
    counterpart_opportunity_id = Column(String, ForeignKey("opportunities.id"), nullable=True)
    match_strength = Column(Integer, nullable=False, default=0)
    match_reason = Column(Text, nullable=True)
    status = Column(String, default="pending")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class OutreachDraft(Base):
    __tablename__ = "outreach_drafts"
    id = Column(String, primary_key=True, default=uuid_str)
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=True)
    opportunity_id = Column(String, ForeignKey("opportunities.id"), nullable=False)
    channel = Column(String, nullable=False)
    subject = Column(String, nullable=True)
    message = Column(Text, nullable=False)
    tone = Column(String, nullable=True)
    cta = Column(String, nullable=True)
    questions = Column(JSON, default=list)
    approval_required = Column(Boolean, default=True)
    approved = Column(Boolean, default=False)
    sent_at = Column(DateTime(timezone=True), nullable=True)
    status = Column(String, default="draft")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Score(Base):
    __tablename__ = "scores"
    id = Column(String, primary_key=True, default=uuid_str)
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=True)
    opportunity_id = Column(String, ForeignKey("opportunities.id"), nullable=False)
    overall_score = Column(Integer, nullable=False)
    subscores = Column(JSON, nullable=False)
    reason = Column(Text, nullable=True)
    risks = Column(JSON, default=list)
    recommended_action = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class Task(Base):
    __tablename__ = "tasks"
    id = Column(String, primary_key=True, default=uuid_str)
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=True)
    opportunity_id = Column(String, ForeignKey("opportunities.id"), nullable=True)
    task_type = Column(String, nullable=False)
    status = Column(String, default="open")
    payload = Column(JSON, default=dict)
    run_at = Column(DateTime(timezone=True), nullable=True)
    last_error = Column(Text, nullable=True)
    attempts = Column(Integer, default=0)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class Alert(Base):
    __tablename__ = "alerts"
    id = Column(String, primary_key=True, default=uuid_str)
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=True)
    opportunity_id = Column(String, ForeignKey("opportunities.id"), nullable=True)
    alert_type = Column(String, nullable=False)
    title = Column(String, nullable=False)
    body = Column(Text, nullable=True)
    severity = Column(String, default="info")
    status = Column(String, default="unread")
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(String, primary_key=True, default=uuid_str)
    organization_id = Column(String, ForeignKey("organizations.id"), nullable=True)
    entity_type = Column(String, nullable=False)
    entity_id = Column(String, nullable=False)
    action = Column(String, nullable=False)
    payload = Column(JSON, default=dict)
    user_id = Column(String, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

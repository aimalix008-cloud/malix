from openai import OpenAI
import os
import json

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY", ""))

EXTRACTION_SCHEMA = {
    "type": "object",
    "properties": {
        "source_type": {"type": "string"},
        "source_name": {"type": "string"},
        "source_url": {"type": ["string", "null"]},
        "external_id": {"type": ["string", "null"]},
        "contact": {
            "type": "object",
            "properties": {
                "full_name": {"type": ["string", "null"]},
                "phone": {"type": ["string", "null"]},
                "email": {"type": ["string", "null"]},
                "company": {"type": ["string", "null"]},
                "role": {"type": ["string", "null"]}
            },
            "required": ["full_name", "phone", "email", "company", "role"],
            "additionalProperties": False
        },
        "opportunity_type": {
            "type": "string",
            "enum": ["buy_request", "sell_offer", "rfq", "shortage", "price_surge", "trend_signal"]
        },
        "product": {
            "type": "object",
            "properties": {
                "name": {"type": ["string", "null"]},
                "brand": {"type": ["string", "null"]},
                "model": {"type": ["string", "null"]},
                "category": {"type": ["string", "null"]},
                "specs": {"type": "object"},
                "condition": {"type": ["string", "null"]},
                "quantity": {"type": ["number", "null"]},
                "unit": {"type": ["string", "null"]}
            },
            "required": ["name", "brand", "model", "category", "specs", "condition", "quantity", "unit"],
            "additionalProperties": False
        },
        "pricing": {
            "type": "object",
            "properties": {
                "quoted_price": {"type": ["number", "null"]},
                "currency": {"type": ["string", "null"]},
                "price_type": {"type": ["string", "null"]},
                "historical_price_hint": {"type": ["number", "null"]}
            },
            "required": ["quoted_price", "currency", "price_type", "historical_price_hint"],
            "additionalProperties": False
        },
        "urgency": {
            "type": "string",
            "enum": ["low", "medium", "high", "critical", "unknown"]
        },
        "intent_summary": {"type": "string"},
        "evidence": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "quote": {"type": "string"},
                    "source_ref": {"type": "string"}
                },
                "required": ["quote", "source_ref"],
                "additionalProperties": False
            }
        },
        "confidence": {"type": "number"},
        "needs_review": {"type": "boolean"},
        "missing_fields": {
            "type": "array",
            "items": {"type": "string"}
        }
    },
    "required": [
        "source_type", "source_name", "source_url", "external_id", "contact",
        "opportunity_type", "product", "pricing", "urgency", "intent_summary",
        "evidence", "confidence", "needs_review", "missing_fields"
    ],
    "additionalProperties": False
}

EXTRACTION_PROMPT = """You are a market intelligence extraction engine.
Convert the input into the exact JSON schema provided.
Extract only what is supported by the source text.
If a field is unknown, use null.
Do not invent facts.
Return concise evidence quotes from the source.
Set needs_review=true when important fields are missing or ambiguous.
Prefer precision over completeness.
Output only valid JSON matching the schema."""

RANKING_SCHEMA = {
    "type": "object",
    "properties": {
        "overall_score": {"type": "integer"},
        "subscores": {
            "type": "object",
            "properties": {
                "intent": {"type": "integer"},
                "match_quality": {"type": "integer"},
                "urgency": {"type": "integer"},
                "price_spread": {"type": "integer"},
                "source_credibility": {"type": "integer"},
                "recency": {"type": "integer"},
                "profit_potential": {"type": "integer"},
                "completeness": {"type": "integer"}
            },
            "required": ["intent", "match_quality", "urgency", "price_spread", "source_credibility", "recency", "profit_potential", "completeness"],
            "additionalProperties": False
        },
        "reason": {"type": "string"},
        "risks": {"type": "array", "items": {"type": "string"}},
        "recommended_action": {
            "type": "string",
            "enum": ["call_now", "message_now", "research_more", "wait", "archive", "manual_review"]
        }
    },
    "required": ["overall_score", "subscores", "reason", "risks", "recommended_action"],
    "additionalProperties": False
}

RANKING_PROMPT = """You are a deal-ranking engine for a market brokerage CRM.
Score the opportunity from 0 to 100 using the provided record.
Score based on: intent, match quality, urgency, price spread, source credibility, recency, profit potential, completeness.
Explain the score in one concise paragraph.
List risks clearly.
Recommend one next action only.
Return valid JSON only."""

OUTREACH_SCHEMA = {
    "type": "object",
    "properties": {
        "channel": {"type": "string"},
        "subject": {"type": ["string", "null"]},
        "message": {"type": "string"},
        "tone": {"type": "string"},
        "cta": {"type": "string"},
        "questions": {"type": "array", "items": {"type": "string"}},
        "approval_required": {"type": "boolean"}
    },
    "required": ["channel", "subject", "message", "tone", "cta", "questions", "approval_required"],
    "additionalProperties": False
}

OUTREACH_PROMPT = """You are a professional broker outreach assistant.
Draft a short, useful outreach message based on the opportunity.
Ask only the most important qualification questions.
Do not be pushy.
Do not claim anything not supported by the record.
Make the message easy to approve and send.
Return valid JSON only."""


def extract_opportunity(raw_text: str) -> dict:
    """Extract structured opportunity data from raw text using OpenAI."""
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": EXTRACTION_PROMPT},
                {"role": "user", "content": raw_text}
            ],
            response_format={"type": "json_object"},
            max_tokens=2000
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        return {"error": str(e), "needs_review": True}


def rank_opportunity(data: dict) -> dict:
    """Score and rank an extracted opportunity using OpenAI."""
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": RANKING_PROMPT},
                {"role": "user", "content": json.dumps(data)}
            ],
            response_format={"type": "json_object"},
            max_tokens=1000
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        return {"error": str(e), "overall_score": 0}


def draft_outreach(opportunity: dict) -> dict:
    """Generate outreach draft for an opportunity using OpenAI."""
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": OUTREACH_PROMPT},
                {"role": "user", "content": json.dumps(opportunity)}
            ],
            response_format={"type": "json_object"},
            max_tokens=800
        )
        return json.loads(response.choices[0].message.content)
    except Exception as e:
        return {"error": str(e), "approval_required": True}

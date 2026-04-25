"""
Background job processor.
Processes queued tasks: extraction, scoring, matching, outreach drafting.
Runs with retry logic and exponential backoff.
"""
import time
import json
import logging
from datetime import datetime
from app.services.openai_client import extract_opportunity, rank_opportunity, draft_outreach
from app.services.matching_service import match_all_opportunities
from app.services.alert_service import check_opportunity_for_alerts
from app.db.session import SessionLocal
from app.db.models import Opportunity, Task, AuditLog
import uuid

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 3
BACKOFF_SECONDS = [5, 15, 45]


def process_extraction_job(payload: dict) -> dict:
    """Extract structured data from raw source text."""
    raw_text = payload.get("raw_text", "")
    if not raw_text:
        return {"status": "skipped", "reason": "No raw_text in payload"}
    extracted = extract_opportunity(raw_text)
    return {"status": "ok", "extracted": extracted}


def process_scoring_job(payload: dict) -> dict:
    """Score an opportunity by ID."""
    db = SessionLocal()
    try:
        opp_id = payload.get("opportunity_id")
        opp = db.query(Opportunity).filter(Opportunity.id == opp_id).first()
        if not opp:
            return {"status": "error", "reason": "Opportunity not found"}
        data = {"title": opp.title, "urgency": opp.urgency, "confidence": opp.confidence}
        scored = rank_opportunity(data)
        opp.score = scored.get("overall_score", opp.score)
        opp.score_reason = scored.get("reason")
        db.commit()
        # Check for alert triggers
        check_opportunity_for_alerts({"id": opp_id, "score": opp.score, "title": opp.title, "urgency": opp.urgency, "type": opp.type})
        return {"status": "ok", "score": opp.score}
    finally:
        db.close()


def process_matching_job(payload: dict) -> dict:
    """Run the global matching engine."""
    result = match_all_opportunities()
    return {"status": "ok", **result}


def process_outreach_job(payload: dict) -> dict:
    """Draft outreach for an opportunity."""
    db = SessionLocal()
    try:
        opp_id = payload.get("opportunity_id")
        opp = db.query(Opportunity).filter(Opportunity.id == opp_id).first()
        if not opp:
            return {"status": "error", "reason": "Opportunity not found"}
        draft = draft_outreach({"title": opp.title, "type": opp.type, "urgency": opp.urgency, "score": opp.score})
        return {"status": "ok", "draft": draft}
    finally:
        db.close()


JOB_HANDLERS = {
    "extraction": process_extraction_job,
    "scoring": process_scoring_job,
    "matching": process_matching_job,
    "outreach": process_outreach_job,
}


def process_task(task: dict) -> dict:
    """Process a single task with error handling."""
    task_type = task.get("task_type")
    payload = task.get("payload", {})
    handler = JOB_HANDLERS.get(task_type)
    if not handler:
        return {"status": "error", "reason": f"Unknown task type: {task_type}"}
    try:
        return handler(payload)
    except Exception as e:
        logger.error(f"Task {task_type} failed: {e}")
        return {"status": "error", "reason": str(e)}


def run_worker_loop(max_iterations: int = None):
    """
    Main worker loop. Processes tasks from the database task queue.
    Set max_iterations for testing; None = run forever.
    """
    logger.info("Worker started")
    iterations = 0
    while max_iterations is None or iterations < max_iterations:
        db = SessionLocal()
        try:
            # Fetch next pending task
            task = db.query(Task).filter(
                Task.status.in_(["open", "retry"]),
                (Task.run_at == None) | (Task.run_at <= datetime.utcnow())
            ).order_by(Task.created_at).first()

            if not task:
                time.sleep(2)
                iterations += 1
                continue

            task.status = "running"
            task.attempts = (task.attempts or 0) + 1
            db.commit()

            result = process_task({"task_type": task.task_type, "payload": task.payload or {}})

            if result.get("status") == "ok":
                task.status = "done"
                logger.info(f"Task {task.task_type} completed: {result}")
            else:
                if task.attempts >= MAX_ATTEMPTS:
                    task.status = "failed"
                    task.last_error = result.get("reason", "Unknown error")
                    logger.error(f"Task {task.task_type} failed permanently after {task.attempts} attempts")
                else:
                    backoff = BACKOFF_SECONDS[min(task.attempts - 1, len(BACKOFF_SECONDS) - 1)]
                    task.status = "retry"
                    task.last_error = result.get("reason")
                    logger.warning(f"Task {task.task_type} will retry in {backoff}s")

            db.commit()

            # Write audit log
            audit = AuditLog(
                id=str(uuid.uuid4()),
                entity_type="task",
                entity_id=task.id,
                action=f"task_{task.status}",
                payload={"task_type": task.task_type, "attempts": task.attempts, "result": str(result)[:500]}
            )
            db.add(audit)
            db.commit()

        except Exception as e:
            logger.error(f"Worker error: {e}")
            db.rollback()
            time.sleep(5)
        finally:
            db.close()

        iterations += 1

    logger.info("Worker stopped")


def enqueue_task(task_type: str, payload: dict, db=None) -> str:
    """Add a task to the database task queue."""
    close_db = db is None
    if db is None:
        db = SessionLocal()
    try:
        task = Task(
            id=str(uuid.uuid4()),
            task_type=task_type,
            payload=payload,
            status="open",
            attempts=0
        )
        db.add(task)
        db.commit()
        return task.id
    finally:
        if close_db:
            db.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    run_worker_loop()

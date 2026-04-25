import json
try:
    import redis
    from app.core.config import settings
    r = redis.from_url(settings.redis_url)
    def enqueue(task_type: str, payload: dict):
        r.lpush("tasks", json.dumps({"task_type": task_type, "payload": payload}))
    def dequeue():
        item = r.rpop("tasks")
        return json.loads(item) if item else None
except Exception:
    def enqueue(task_type, payload): pass
    def dequeue(): return None

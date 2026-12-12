"""Entry point for running the skill behind a Lambda Function URL.

Alexa can't invoke Lambda directly in every region, but it can call any HTTPS
endpoint. This unwraps the Function URL's HTTP event, passes the Alexa request
to the original handler and wraps the reply back into an HTTP response.
"""
import base64
import json
import os
from datetime import datetime, timezone

from lambda_function import lambda_handler

SKILL_ID = os.environ.get("alexa_skill_id", "").strip()
MAX_AGE_S = 150  # Alexa's own limit for request timestamps


def _reply(status, body):
    return {"statusCode": status, "headers": {"Content-Type": "application/json"}, "body": json.dumps(body)}


def handler(event, context):
    raw = event.get("body") or ""
    if event.get("isBase64Encoded"):
        raw = base64.b64decode(raw).decode()
    try:
        req = json.loads(raw)
        app_id = (req.get("context", {}).get("System", {}).get("application", {}).get("applicationId")
                  or req.get("session", {}).get("application", {}).get("applicationId"))
        ts = datetime.fromisoformat(req["request"]["timestamp"].replace("Z", "+00:00"))
    except (ValueError, KeyError, TypeError, AttributeError):
        return _reply(400, {"error": "bad request"})
    # The URL is public: only answer this skill's requests, and only fresh ones.
    if not SKILL_ID or app_id != SKILL_ID:
        return _reply(403, {"error": "wrong skill"})
    if abs((datetime.now(timezone.utc) - ts).total_seconds()) > MAX_AGE_S:
        return _reply(400, {"error": "stale request"})
    return _reply(200, lambda_handler(req, context))

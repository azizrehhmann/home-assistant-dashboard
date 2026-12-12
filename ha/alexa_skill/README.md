# Alexa skill wrapper

`url_handler.py` lets the HomeAssistantAssistAWS skill run behind a Lambda Function URL, because Alexa can't invoke Lambda ARNs in eu-north-1.

- Add it to the release zip `lambda_functions_v0.40.zip` from github.com/fabianosan/HomeAssistantAssistAWS (`zip lambda_functions_v0.40.zip url_handler.py`).
- Lambda handler: `url_handler.handler`.
- Required env var: `alexa_skill_id`.
- Requests from other skills are rejected with 403; requests older than 150 s are rejected too.
- Full setup: Phase F3 in `deploy.md`.

"""Motohaus REST API Lambda. Response shapes match the existing React client."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path
import uuid
from mysql_store import data_sql

def respond(status, payload):
    return {"statusCode": status, "headers": {"Content-Type": "application/json", "Cache-Control": "no-store"}, "body": json.dumps(payload)}

def contact_fields(event):
    """Decode JSON; Bash validates the contact contract before any DB call."""
    body = event.get("body")
    if event.get("isBase64Encoded") or not isinstance(body, str) or len(body.encode()) > 4096:
        raise ValueError("Invalid request body.")
    value = json.loads(body)
    if not isinstance(value, dict):
        raise ValueError("Invalid request body.")
    fields = []
    for key, limit in (("requestId", 36), ("name", 120), ("phone", 30), ("interest", 40)):
        field = value.get(key)
        if not isinstance(field, str) or re.search(r"[\x00-\x1f]", field):
            raise ValueError("Invalid contact field.")
        field = field.strip()
        if len(field) > limit:
            raise ValueError("Contact field is too long.")
        fields.append(field)
    request = "\0".join(["yes" if value.get("consent") is True else "no", *fields, ""]).encode()
    shell = os.environ.get("MOTO_TEST_BASH", "bash") if sys.platform == "win32" else "/bin/bash"
    command = subprocess.run([shell, str(Path(__file__).with_name("contact.sh"))],
                             input=request, capture_output=True, timeout=3, check=False)
    if command.returncode == 10:
        raise ValueError("Invalid contact.")
    if command.returncode or command.stdout != b"save":
        raise RuntimeError("Contact validation did not complete.")
    return fields

def authorized(event):
    c = ((event.get("requestContext") or {}).get("authorizer") or {}).get("claims") or {}
    groups = c.get("cognito:groups") or []
    if isinstance(groups, str):
        groups = re.split(r'[\s,\[\]"]+', groups)
    return isinstance(groups, list) and "administrators" in groups and c.get("token_use") == "id" and c.get("aud") == os.environ["CLIENT_ID"]

def submit(event):
    request_id, name, phone, interest = contact_fields(event)
    data_sql("INSERT INTO contact_requests (request_id,name,email,phone,interest) VALUES (%s,%s,'',%s,%s) "
             "ON DUPLICATE KEY UPDATE request_id=request_id",
             (request_id, name, phone, interest))
    return respond(202, {"message": "Request saved.", "requestId": request_id})

def people(event):
    if not authorized(event):
        return respond(403, {"message": "Administrator access required."})
    cursor = (event.get("queryStringParameters") or {}).get("cursor", "")
    if not isinstance(cursor, str) or (cursor and str(uuid.UUID(cursor)) != cursor):
        raise ValueError("Invalid cursor.")
    rows = data_sql("SELECT request_id,name,phone,interest,"
                    "DATE_FORMAT(created_at,'%%Y-%%m-%%d %%H:%%i:%%s') AS created_at "
                    "FROM contact_requests WHERE request_id > %s ORDER BY request_id LIMIT 51", (cursor,))
    return respond(200, {"people": rows[:50], "next_cursor": rows[49]["request_id"] if len(rows) > 50 else ""})

ROUTES = {("POST", "/api/contact"): ("contact_write", submit), ("GET", "/api/people"): ("contact_read", people)}

def handle_bash(event, _):
    route = ROUTES.get((event.get("httpMethod"), event.get("path")))
    if route is None:
        return respond(404, {"message": "Not found."})
    operation, dispatch = route
    try:
        result = dispatch(event)
    except ValueError:
        result = respond(400, {"message": "Invalid request."})
    except Exception:
        result = respond(503, {"message": "Unable to complete your request. Please retry."})
    code = result["statusCode"]
    print(json.dumps({"operation": operation, "status": "success" if code < 400 else "error" if code >= 500 else "rejected", "statusCode": code}))
    return result

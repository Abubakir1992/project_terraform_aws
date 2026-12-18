"""Motohaus REST API Lambda. Response shapes match the existing React client."""
import json
import os
import re
import uuid
from mysql_store import data_sql

def respond(status, payload):
    return {"statusCode": status, "headers": {"Content-Type": "application/json", "Cache-Control": "no-store"}, "body": json.dumps(payload)}

def parse(event):
    body = event.get("body")
    if event.get("isBase64Encoded") or not isinstance(body, str) or len(body.encode()) > 4096:
        raise ValueError("Invalid request body.")
    value = json.loads(body)
    if not isinstance(value, dict) or value.get("consent") is not True:
        raise ValueError("Consent is required.")
    keys = {"name": 120, "phone": 30, "interest": 40, "requestId": 36}
    for field, limit in keys.items():
        v = value.get(field)
        if not isinstance(v, str) or not 0 < len(v.strip()) <= limit or re.search(r"[\x00-\x1f]", v):
            raise ValueError("Complete the required fields.")
        value[field] = v.strip()
    if str(uuid.UUID(value["requestId"])) != value["requestId"]:
        raise ValueError("Invalid request ID.")
    if not re.fullmatch(r"[+()0-9 .-]{7,30}", value["phone"]) or len(re.sub(r"\D","",value["phone"])) < 7:
        raise ValueError("Enter a valid phone number.")
    if value["interest"] not in {"All motorcycles", "Sport", "Heritage", "Adventure"}:
        raise ValueError("Choose a valid interest.")
    return value

def authorized(event):
    c = ((event.get("requestContext") or {}).get("authorizer") or {}).get("claims") or {}
    groups = c.get("cognito:groups") or []
    if isinstance(groups, str):
        groups = re.split(r'[\s,\[\]"]+', groups)
    return isinstance(groups, list) and "administrators" in groups and c.get("token_use") == "id" and c.get("aud") == os.environ["CLIENT_ID"]

def submit(event):
    lead = parse(event)
    data_sql("INSERT INTO contact_requests (request_id,name,email,phone,interest) VALUES (%s,%s,'',%s,%s) "
             "ON DUPLICATE KEY UPDATE request_id=request_id",
             (lead["requestId"], lead["name"], lead["phone"], lead["interest"]))
    return respond(202, {"message": "Request saved.", "requestId": lead["requestId"]})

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

def handle(event, _):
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

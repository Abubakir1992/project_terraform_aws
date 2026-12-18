"""Motohaus REST API Lambda. Response shapes match the existing React client."""
import json
import os
import re
import ssl
import uuid
from pathlib import Path

SCHEMA = """CREATE TABLE IF NOT EXISTS contact_requests (
 request_id CHAR(36) PRIMARY KEY, name VARCHAR(120) NOT NULL,
 email VARCHAR(254) NOT NULL DEFAULT '', phone VARCHAR(30) NOT NULL,
 interest VARCHAR(40) NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"""
READY = False

def respond(status, payload):
    return {"statusCode": status, "headers": {"Content-Type": "application/json", "Cache-Control": "no-store"}, "body": json.dumps(payload)}

def connect():
    import boto3
    import pymysql
    from botocore.config import Config
    client = boto3.client("secretsmanager", config=Config(connect_timeout=2, read_timeout=4, retries={"total_max_attempts": 1}))
    secret = json.loads(client.get_secret_value(SecretId=os.environ["SECRET_ARN"])["SecretString"])
    tls = ssl.create_default_context(cafile=str(Path(__file__).with_name("rds-ca-bundle.pem")))
    return pymysql.connect(host=os.environ["DB_HOST"], user=secret["username"],
        password=secret["password"], database=os.environ["DATABASE"], ssl=tls,
        autocommit=True, connect_timeout=4, read_timeout=5, write_timeout=5,
        charset="utf8mb4", cursorclass=pymysql.cursors.DictCursor)

def data_sql(sql, parameters):
    global READY
    with connect() as conn, conn.cursor() as cur:
        if not READY:
            cur.execute(SCHEMA)
            READY = True
        cur.execute(sql, parameters)
        return cur.fetchall() if cur.description else []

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

def handle(event, context):
    try:
        route = event.get("httpMethod"), event.get("path")
        if route == ("POST", "/api/contact"):
            v = parse(event)
            data_sql("INSERT INTO contact_requests (request_id,name,email,phone,interest) VALUES (%s,%s,'',%s,%s) ON DUPLICATE KEY UPDATE request_id=request_id",
                     (v["requestId"], v["name"], v["phone"], v["interest"]))
            print(json.dumps({"operation":"contact_write", "status":"success"}))
            return respond(202, {"message": "Request saved.", "requestId": v["requestId"]})
        if route == ("GET", "/api/people"):
            if not authorized(event):
                return respond(403, {"message": "Administrator access required."})
            cursor = (event.get("queryStringParameters") or {}).get("cursor", "")
            if not isinstance(cursor, str) or (cursor and str(uuid.UUID(cursor)) != cursor):
                raise ValueError("Invalid cursor.")
            rows = data_sql("SELECT request_id,name,phone,interest,DATE_FORMAT(created_at,'%%Y-%%m-%%d %%H:%%i:%%s') AS created_at FROM contact_requests WHERE request_id > %s ORDER BY request_id LIMIT 51", (cursor,))
            print(json.dumps({"operation":"contact_read", "status":"success"}))
            return respond(200, {"people":rows[:50], "next_cursor":rows[49]["request_id"] if len(rows)>50 else ""})
        return respond(404, {"message":"Not found."})
    except ValueError:
        return respond(400, {"message":"Invalid request."})
    except Exception:
        print(json.dumps({"operation":"contact_api", "status":"error"}))
        return respond(503, {"message":"Unable to complete your request. Please retry."})

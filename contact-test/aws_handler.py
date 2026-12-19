"""For a separate test Lambda behind API Gateway HTTP API JWT authorization only."""
import json
import os
from core import PATH, ROLES, dispatch


def contacts(event, _context):
    request = event.get("requestContext", {})
    http = request.get("http", {})
    method = http.get("method")
    path = event.get("rawPath")
    origin = {k.lower(): v for k, v in (event.get("headers") or {}).items()}.get("origin")
    origins = set(filter(None, os.environ["FIXTURE_ALLOWED_ORIGINS"].split(",")))
    claims = request.get("authorizer", {}).get("jwt", {}).get("claims", {})
    raw_groups = claims.get("cognito:groups", [])
    if isinstance(raw_groups, str):
        # API Gateway may flatten Cognito groups to a bracketed comma-separated string.
        raw_groups = [part.strip() for part in raw_groups.strip("[]").split(",")]
    role = None
    if (claims.get("token_use") == "access"
            and claims.get("iss") == os.environ["FIXTURE_ISSUER"]
            and claims.get("client_id") == os.environ["FIXTURE_CLIENT_ID"]):
        role = ROLES.get(method) if ROLES.get(method) in raw_groups else "authenticated"
    if origin and origin not in origins:
        code, result = 403, {"error": "origin"}
    elif path != PATH or method not in ROLES or not role or role == "authenticated":
        code, result = dispatch(method, path, role, "", None)
    elif event.get("isBase64Encoded") or (method == "POST" and not isinstance(event.get("body"), str)):
        code, result = 400, {"error": "invalid_fixture"}
    else:
        from mysql_store import MySQL
        try:
            code, result = dispatch(method, path, role, event.get("body") or "", MySQL())
        except Exception:
            # Deliberately avoid logging request, exception arguments, or SQL.
            code, result = 503, {"error": "storage_unavailable"}
    headers = {"Content-Type": "application/json", "Cache-Control": "no-store", "Vary": "Origin"}
    if origin in origins:
        headers["Access-Control-Allow-Origin"] = origin
    return {"statusCode": code, "headers": headers, "body": json.dumps(result)}

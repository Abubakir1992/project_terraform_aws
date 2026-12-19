"""Contract shared by local fixture demo and separately packaged AWS handler."""
import json
import re

PATH = "/api/test-contacts"
ROLES = {"GET": "test-contact-reader", "POST": "test-contact-writer"}
PHONE = re.compile(r"\+1 202 555 01[0-9]{2}")
EMAIL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_+-]*(?:\.[A-Za-z0-9_+-]+)*@example\.(?:test|com)", re.I)
NAME = re.compile(r"[A-Za-z][A-Za-z .'-]{0,47}")


def dispatch(method, path, role, body, store):
    if path != PATH:
        return 404, {"error": "not_found"}
    if method not in ROLES:
        return 405, {"error": "method_not_allowed"}
    if role != ROLES[method]:
        return (401 if not role else 403), {"error": "unauthorized"}
    if method == "GET":
        return 200, {"contacts": store.list()}
    try:
        if len(body) > 2048:
            return 413, {"error": "too_large"}
        obj = json.loads(body)
        if not isinstance(obj, dict) or set(obj) != {"name", "phone", "email"}:
            raise ValueError()
        for key, regex in [("name", NAME), ("phone", PHONE), ("email", EMAIL)]:
            if not isinstance(obj[key], str) or not regex.fullmatch(obj[key]):
                raise ValueError()
        mailbox, domain = obj["email"].rsplit("@", 1)
        if len(mailbox) > 64:
            raise ValueError()
        obj["email"] = f"{mailbox}@{domain.lower()}"
    except (TypeError, ValueError, UnicodeError):
        return 400, {"error": "invalid_fixture"}
    return 201, {"id": store.insert(obj)}

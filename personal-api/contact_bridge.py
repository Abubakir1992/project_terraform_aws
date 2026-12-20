"""Translate API Gateway JSON to the Bash contact request contract."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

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

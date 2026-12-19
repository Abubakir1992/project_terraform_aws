"""Sandbox Standard RDS MySQL adapter; never point it at production."""
import json
import os
import ssl
from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import uuid4

import boto3
import pymysql


class MySQL:
    @contextmanager
    def connect(self):
        secret_id = os.environ["FIXTURE_SECRET_ARN"]
        secret = json.loads(boto3.client("secretsmanager").get_secret_value(SecretId=secret_id)["SecretString"])
        tls = ssl.create_default_context(cafile=os.environ["FIXTURE_RDS_CA_BUNDLE"])
        if not tls.check_hostname or tls.verify_mode != ssl.CERT_REQUIRED:
            raise RuntimeError("RDS TLS verification required")
        conn = pymysql.connect(host=os.environ["FIXTURE_DB_HOST"], user=secret["username"],
                               password=secret["password"], database="synthetic_contact_test",
                               ssl=tls, ssl_verify_cert=True, ssl_verify_identity=True,
                               connect_timeout=4, read_timeout=4, write_timeout=4)
        try:
            yield conn
        finally:
            conn.close()

    def insert(self, record):
        ident = str(uuid4())
        timestamp = datetime.now(timezone.utc).replace(tzinfo=None)
        with self.connect() as conn, conn.cursor() as cur:
            cur.execute("INSERT INTO fixture_contact (id,name,phone,email,created_at) VALUES (%s,%s,%s,%s,%s)",
                        (ident, record["name"], record["phone"], record["email"], timestamp))
            conn.commit()
        return ident

    def list(self):
        with self.connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT id,name,phone,email,created_at FROM fixture_contact ORDER BY created_at DESC,id DESC LIMIT 100")
            return [dict(id=i, name=n, phone=p, email=e, createdAt=t.replace(tzinfo=timezone.utc).isoformat())
                    for i,n,p,e,t in cur.fetchall()]

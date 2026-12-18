import json
import os
import ssl
from pathlib import Path

SCHEMA = """CREATE TABLE IF NOT EXISTS contact_requests (
 request_id CHAR(36) PRIMARY KEY, name VARCHAR(120) NOT NULL,
 email VARCHAR(254) NOT NULL DEFAULT '', phone VARCHAR(30) NOT NULL,
 interest VARCHAR(40) NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"""
READY = False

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

"""Prepare a deployable Lambda ZIP input directory; no AWS calls."""
import pathlib
import shutil
import subprocess
import sys
import urllib.request
root = pathlib.Path(__file__).resolve().parents[1]
dest = root / "build" / "mysql-lambda"
dest.mkdir(parents=True, exist_ok=True)
subprocess.run([sys.executable, "-m", "pip", "install", "--disable-pip-version-check", "--no-deps", "--no-compile", "--upgrade",
                "--target", str(dest), "PyMySQL==1.1.2"], check=True)
for filename in ("handler.py", "mysql_store.py", "contact.sh", "contact_bridge.py"):
    shutil.copy2(root / "personal-api" / filename, dest / filename)
with urllib.request.urlopen("https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem", timeout=30) as response:
    certs = response.read()
if b"-----BEGIN CERTIFICATE-----" not in certs:
    raise RuntimeError("Expected the official RDS certificate bundle")
(dest / "rds-ca-bundle.pem").write_bytes(certs)

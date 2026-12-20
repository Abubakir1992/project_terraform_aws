"""Compatibility entry point for the Amazon Linux 2023 Bash Lambda package."""
import pathlib
import subprocess
root = pathlib.Path(__file__).resolve().parents[1]
subprocess.run(["bash", str(root / "scripts/build-bash-lambda.sh"),
                "personal-api", "build/mysql-lambda"], cwd=root, check=True)

#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
check() {
  local expected
  if ! expected=$(terraform -chdir=terraform-aws-webpage output -raw mysql_frontend_release_host 2>/dev/null) || [[ -z "$expected" ]]; then
    echo "Release blocked: MySQL cutover has not been approved in Terraform state." >&2
    return 1
  fi
  if ! aws lambda get-function-configuration --region us-east-1 --function-name webpage-personal-api --output json |
    jq -e --arg host "$expected" '
      .State == "Active" and .LastUpdateStatus == "Successful"
      and .Runtime == "python3.12" and .Handler == "handler.handle_bash"
      and .Environment.Variables.DB_HOST == $host' >/dev/null; then
    echo "Release blocked: live Lambda does not match the approved MySQL endpoint and handler." >&2
    return 1
  fi
}
check

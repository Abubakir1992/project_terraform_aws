#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
SCHEMA="CREATE TABLE IF NOT EXISTS contact_requests (request_id CHAR(36) PRIMARY KEY, name VARCHAR(120) NOT NULL, email VARCHAR(254) NOT NULL DEFAULT '', phone VARCHAR(30) NOT NULL, interest VARCHAR(40) NOT NULL, created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
event=$(cat)
respond() {
  local code=$1 body=$2
  json --argjson code "$code" --arg body "$body" '{statusCode:$code,headers:{"Content-Type":"application/json","Cache-Control":"no-store"},body:$body}'
  if [[ -n "${op:-}" ]]; then
    local status=success
    ((code<400)) || status=rejected
    ((code<500)) || status=error
    json --arg operation "$op" --arg status "$status" --argjson statusCode "$code" '{operation:$operation,status:$status,statusCode:$statusCode}' >&2
  fi
}
invalid() { respond 400 '{"message":"Invalid request."}'; }
unavailable() { respond 503 '{"message":"Unable to complete your request. Please retry."}'; }
case "$(jq -r '[.httpMethod,.path]|join(" ")' <<<"$event")" in
  'POST /api/contact')
    op=contact_write
    if ! lead=$(jq -ce '
      select(.isBase64Encoded!=true and (.body|type=="string" and utf8bytelength<=4096)) |
      .body|fromjson|select(type=="object" and .consent==true) |
      def clean($n): select(type=="string" and (explode|all(.>=32)))|gsub("^\\s+|\\s+$";"")|select(length>0 and length<=$n);
      {name:(.name|clean(120)),phone:(.phone|clean(30)),interest:(.interest|clean(40)),requestId:(.requestId|clean(36))}
    ' <<<"$event" 2>/dev/null); then invalid; exit; fi
    name=$(jq -r .name <<<"$lead"); phone=$(jq -r .phone <<<"$lead"); interest=$(jq -r .interest <<<"$lead"); id=$(jq -r .requestId <<<"$lead")
    digits=${phone//[^0-9]/}
    if ! valid_uuid "$id" || ! [[ "$phone" =~ ^[+()0-9\ .-]{7,30}$ && ${#digits} -ge 7 ]] || ! [[ "$interest" == 'All motorcycles' || "$interest" == Sport || "$interest" == Heritage || "$interest" == Adventure ]]; then invalid; exit; fi
    if ! db "INSERT INTO contact_requests (request_id,name,email,phone,interest) VALUES ($(hex_sql "$id"),$(hex_sql "$name"),'',$(hex_sql "$phone"),$(hex_sql "$interest")) ON DUPLICATE KEY UPDATE request_id=request_id;" >/dev/null; then unavailable; exit; fi
    respond 202 "$(json --arg id "$id" '{message:"Request saved.",requestId:$id}')"
    ;;
  'GET /api/people')
    op=contact_read
    claims=$(jq -c '.requestContext.authorizer.claims // {}' <<<"$event")
    if ! jq -e --arg client "${CLIENT_ID:-}" '.token_use=="id" and .aud==$client and $client!=""' <<<"$claims" >/dev/null || ! jq -c '."cognito:groups"' <<<"$claims" | has_group administrators; then respond 403 '{"message":"Administrator access required."}'; exit; fi
    if ! cursor=$(jq -er '(.queryStringParameters.cursor // "")|strings' <<<"$event"); then invalid; exit; fi
    if [[ -n "$cursor" ]] && ! valid_uuid "$cursor"; then invalid; exit; fi
    if ! rows=$(db "SELECT JSON_OBJECT('request_id',request_id,'name',name,'phone',phone,'interest',interest,'created_at',DATE_FORMAT(created_at,'%Y-%m-%d %H:%i:%s')) FROM contact_requests WHERE request_id > $(hex_sql "$cursor") ORDER BY request_id LIMIT 51;" | jq -cs '.'); then unavailable; exit; fi
    respond 200 "$(jq -c '{people:.[0:50],next_cursor:(if length>50 then .[49].request_id else "" end)}' <<<"$rows")"
    ;;
  *) respond 404 '{"message":"Not found."}' ;;
esac

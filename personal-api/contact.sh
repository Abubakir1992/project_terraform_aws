#!/usr/bin/env bash
# Read NUL-separated fixture-independent fields without evaluating input.
set -euo pipefail
export LC_ALL=C
IFS= read -r -d '' consent
IFS= read -r -d '' request_id
IFS= read -r -d '' name
IFS= read -r -d '' phone
IFS= read -r -d '' interest

[[ $consent == yes && -n $name ]] || exit 10
[[ $request_id =~ ^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$ ]] || exit 10
phone_pattern='^[+()0-9 .-]{7,30}$'
[[ $phone =~ $phone_pattern ]] || exit 10
digits=${phone//[^0-9]/}
(( ${#digits} >= 7 )) || exit 10
case $interest in
  'All motorcycles'|Sport|Heritage|Adventure) ;;
  *) exit 10 ;;
esac
# The adapter executes one parameterized insert. No personal fields are printed.
printf '%s' save

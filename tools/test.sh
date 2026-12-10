#!/usr/bin/env bash
# The modules' own tests, each run in a new throwaway database.
#
#   tools/test.sh                     every module
#   tools/test.sh screen_remark       one or several
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
compose=(docker compose -f "$here/compose.test.yml")
modules=("$@")
if [ ${#modules[@]} -eq 0 ]; then
  modules=($(cd "$here/.." && ls -d */__manifest__.py | xargs -n1 dirname))
fi
"${compose[@]}" up -d db >/dev/null
trap '"${compose[@]}" down >/dev/null 2>&1' EXIT
until "${compose[@]}" exec -T db pg_isready -U odoo >/dev/null 2>&1; do sleep 1; done
list=$(IFS=,; echo "${modules[*]}")
tags=$(printf '/%s,' "${modules[@]}"); tags=${tags%,}
log=$(mktemp)
"${compose[@]}" run --rm --no-deps -T odoo \
  -d test_modules -i "$list" --test-tags "$tags" --stop-after-init --log-level=test 2>&1 | tee "$log" \
  | grep -E "(ERROR|FAIL|odoo.tests.result|tests? .*queries)" || true
# What Odoo says it will remove, about our own code: the next version starts here.
if grep -E "py\.warnings: /mnt/(odoo-screen|probe)/" "$log"; then
  echo "Deprecated in this Odoo: see the warnings above." >&2
  exit 1
fi
grep -qE "0 failed, 0 error\(s\) of [1-9][0-9]* tests" "$log" && ! grep -qE " (ERROR|CRITICAL) " "$log"

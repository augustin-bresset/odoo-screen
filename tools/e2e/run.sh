#!/usr/bin/env bash
# The page driven by a headless browser: a throwaway Odoo with screen_point, screen_remark,
# screen_info, screen_use and the probe, then the tests of tools/e2e.
#
#   tools/e2e/run.sh                 every test
#   tools/e2e/run.sh -k zones        some (pytest arguments)
#   KEEP=1 tools/e2e/run.sh          leave Odoo running afterwards, on http://127.0.0.1:8095
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
compose=(docker compose -f "$here/../compose.test.yml")
port="${BONE_ODOO_PORT:-8095}"
"${compose[@]}" up -d db >/dev/null 2>&1
[ -z "${KEEP:-}" ] && trap '"${compose[@]}" down >/dev/null 2>&1' EXIT
until "${compose[@]}" exec -T db pg_isready -U odoo >/dev/null 2>&1; do sleep 1; done
if ! "${compose[@]}" exec -T db psql -U odoo -lqt | cut -d'|' -f1 | grep -qw odoo_screen_test; then
  "${compose[@]}" run --rm --no-deps -T odoo -d odoo_screen_test -i screen_point,screen_remark,screen_info,screen_use,remark_probe \
    --stop-after-init --log-level=warn >/dev/null
fi
"${compose[@]}" up -d odoo >/dev/null 2>&1
for _ in $(seq 1 60); do
  curl -sf -o /dev/null "http://127.0.0.1:$port/web/login" && break
  sleep 1
done
cd "$here"
# Playwright pinned: a new one asks for a browser of its own (`playwright install chromium-headless-shell`)
ODOO_URL="http://127.0.0.1:$port" uv run --quiet --with pytest --with playwright==1.65.2 \
  pytest -q -p no:cacheprovider "$@"

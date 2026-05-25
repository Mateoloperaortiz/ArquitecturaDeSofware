#!/bin/sh
set -eu

BASE_URL="${1:-${BASE_URL:-http://localhost}}"
STRICT_EXTERNALS="${STRICT_EXTERNALS:-0}"
TMP_DIR="$(mktemp -d)"
VERIFY_USER="verify_$(date +%s)_$$"
VERIFY_PASSWORD="Verify$(date +%s)!"

cleanup() {
  rm -rf "$TMP_DIR"
}
trap cleanup EXIT

fetch_json() {
  path="$1"
  output="$2"
  url="${BASE_URL%/}$path"
  printf '==> GET %s\n' "$url"
  curl -fsS "$url" -H 'Accept: application/json' -o "$output"
  python3 -m json.tool "$output" >/dev/null
}

fetch_json "/health" "$TMP_DIR/health.json"
fetch_json "/api/v1/system-info" "$TMP_DIR/system-info.json"
fetch_json "/api/v1/integraciones/aliado" "$TMP_DIR/aliado.json"
fetch_json "/api/v1/integraciones/open-charge-map" "$TMP_DIR/open-charge-map.json"

printf '==> POST %s\n' "${BASE_URL%/}/api/v1/auth/registro"
TOKEN="$(
  curl -fsS "${BASE_URL%/}/api/v1/auth/registro" \
    -H 'Accept: application/json' \
    -H 'Content-Type: application/json' \
    -d "{\"username\":\"${VERIFY_USER}\",\"password\":\"${VERIFY_PASSWORD}\",\"email\":\"${VERIFY_USER}@eafit.edu.co\"}" \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["access_token"])'
)"

printf '==> GET %s\n' "${BASE_URL%/}/api/v1/cuenta"
curl -fsS "${BASE_URL%/}/api/v1/cuenta" \
  -H 'Accept: application/json' \
  -H "Authorization: Bearer ${TOKEN}" \
  -o "$TMP_DIR/cuenta.json"
python3 -m json.tool "$TMP_DIR/cuenta.json" >/dev/null

python3 - "$TMP_DIR/system-info.json" <<'PY'
import json
import sys

payload = json.load(open(sys.argv[1], encoding="utf-8"))
services = {item.get("name") for item in payload.get("services", [])}
expected = {
    "web-bff",
    "reservas-service",
    "operacion-service",
    "pagos-service",
    "integraciones-service",
    "usuarios-service",
}
missing = sorted(expected - services)
if missing:
    raise SystemExit(f"Faltan servicios en system-info: {', '.join(missing)}")

architecture = payload.get("architecture") or {}
if architecture.get("business_api_migration_percentage", 0) < 70:
    raise SystemExit("El porcentaje de migracion de APIs de negocio no soporta el bonus")
if architecture.get("django_role") != "web-bff-ui-admin":
    raise SystemExit("Django debe quedar documentado como BFF/UI/admin")
PY

python3 - "$TMP_DIR/cuenta.json" <<'PY'
import json
import sys

payload = json.load(open(sys.argv[1], encoding="utf-8"))
required = {"id", "username", "estado_cuenta", "strikes_no_show"}
missing = sorted(required - set(payload))
if missing:
    raise SystemExit(f"Contrato de cuenta incompleto: {', '.join(missing)}")
PY

if [ "$STRICT_EXTERNALS" = "1" ]; then
  python3 - "$TMP_DIR/aliado.json" "$TMP_DIR/open-charge-map.json" <<'PY'
import json
import sys

ally = json.load(open(sys.argv[1], encoding="utf-8"))
ocm = json.load(open(sys.argv[2], encoding="utf-8"))

if ally.get("available") is not True:
    raise SystemExit("ALLY_BASE_URL no esta demostrando una integracion real disponible")
if ocm.get("available") is not True or ocm.get("configuration_required") is True:
    raise SystemExit("OPEN_CHARGE_MAP_API_KEY no esta demostrando una integracion real disponible")
if not isinstance(ocm.get("stations"), list):
    raise SystemExit("Open Charge Map no retorno estaciones adaptadas")
PY
else
  printf '==> STRICT_EXTERNALS=0: integraciones externas aceptan fallback resiliente.\n'
fi

printf '\nEntrega 2 verificada contra %s\n' "$BASE_URL"

#!/usr/bin/env bash
# Bootstrap manual de CargaYA en una EC2 Amazon Linux 2023 dentro de AWS Academy.
# Se ejecuta si el UserData del CloudFormation falló o si se quiere reprovisionar la instancia.
#
# Uso:
#   scp -i ~/.ssh/cargaya-aws scripts/aws-bootstrap.sh ec2-user@<EIP>:/tmp/
#   ssh -i ~/.ssh/cargaya-aws ec2-user@<EIP> "bash /tmp/aws-bootstrap.sh"
#
# Variables opcionales:
#   REPO_URL    URL del repo (default https://github.com/MateoLoperaOrtiz/ArquitecturaDeSofware.git)
#   GIT_BRANCH  rama (default main)
#   ALLY_BASE_URL, OPEN_CHARGE_MAP_API_KEY   se inyectan al .env si están definidas

set -euo pipefail

REPO_URL="${REPO_URL:-https://github.com/MateoLoperaOrtiz/ArquitecturaDeSofware.git}"
GIT_BRANCH="${GIT_BRANCH:-main}"
APP_DIR="/home/ec2-user/ArquitecturaDeSofware"

log() { printf "\n[%s] %s\n" "$(date +%H:%M:%S)" "$*"; }

# 1) Paquetes base + Docker --------------------------------------------------
if ! command -v docker >/dev/null 2>&1; then
  log "Instalando Docker y git"
  sudo dnf update -y
  sudo dnf install -y docker git
  sudo systemctl enable --now docker
  sudo usermod -aG docker ec2-user
fi

if ! docker compose version >/dev/null 2>&1; then
  log "Instalando docker compose v2"
  sudo mkdir -p /usr/local/lib/docker/cli-plugins
  sudo curl -sSL \
    https://github.com/docker/compose/releases/download/v2.29.7/docker-compose-linux-x86_64 \
    -o /usr/local/lib/docker/cli-plugins/docker-compose
  sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
fi

# 2) Clonar / actualizar -----------------------------------------------------
if [ ! -d "$APP_DIR" ]; then
  log "Clonando repo en $APP_DIR"
  git clone --branch "$GIT_BRANCH" "$REPO_URL" "$APP_DIR"
else
  log "Actualizando repo existente"
  cd "$APP_DIR"
  git fetch origin
  git checkout "$GIT_BRANCH"
  git pull --ff-only origin "$GIT_BRANCH"
fi
cd "$APP_DIR"

# 3) Generar .env (preserva si ya existe) -----------------------------------
if [ ! -f .env ]; then
  log "Generando .env de producción"
  PUBLIC_IP=$(curl -fsS http://169.254.169.254/latest/meta-data/public-ipv4 2>/dev/null || echo "localhost")
  SECRET=$(python3 -c "import secrets;print(secrets.token_urlsafe(64))")
  JWT=$(python3 -c "import secrets;print(secrets.token_urlsafe(48))")

  cat > .env <<EOF
APP_ENV=production
APP_VERSION=2026.2
DEPLOYMENT_TARGET=aws-academy-ec2

DJANGO_DEBUG=0
DJANGO_SECRET_KEY=$SECRET
DJANGO_ALLOWED_HOSTS=$PUBLIC_IP,localhost,127.0.0.1,web-bff
DJANGO_CSRF_TRUSTED_ORIGINS=http://$PUBLIC_IP,https://$PUBLIC_IP

DB_ENGINE=postgres
DB_HOST=postgres
DB_PORT=5432
DB_NAME=cargaya
DB_USER=cargaya
DB_PASSWORD=cargaya

REDIS_URL=redis://redis:6379/0
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0

SERVICE_PROXY_ENABLED=1
INTERNAL_SERVICE_TIMEOUT=3
RESERVAS_SERVICE_URL=http://reservas-service:5001
OPERACION_SERVICE_URL=http://operacion-service:5002
PAGOS_SERVICE_URL=http://pagos-service:5003
INTEGRACIONES_SERVICE_URL=http://integraciones-service:5004
USUARIOS_SERVICE_URL=http://usuarios-service:5005

JWT_SECRET=$JWT
JWT_ALGORITHM=HS256
JWT_ACCESS_TTL_MINUTES=60
JWT_REFRESH_TTL_DAYS=7

PAYMENT_BACKEND=MOCK
TARIFA_KWH=1200
TARIFA_IDLE_POR_MINUTO=250
PENALIDAD_NO_SHOW=12000
RESERVA_GRACIA_MINUTOS=10
IDLE_TOLERANCIA_MINUTOS=5
UMBRAL_BLOQUEO_NO_SHOW=3

ALLY_BASE_URL=${ALLY_BASE_URL:-}
ALLY_TIMEOUT=2.5
ALLY_CACHE_TTL=300

OPEN_CHARGE_MAP_BASE_URL=https://api.openchargemap.io/v3/poi/
OPEN_CHARGE_MAP_API_KEY=${OPEN_CHARGE_MAP_API_KEY:-}
OPEN_CHARGE_MAP_TIMEOUT=2.5
OPEN_CHARGE_MAP_CACHE_TTL=600

MAP_DEFAULT_LAT=6.244203
MAP_DEFAULT_LNG=-75.581215
MAP_DEFAULT_ZOOM=12
EOF
else
  log ".env ya existe, no se sobrescribe"
fi

# 4) Build + up --------------------------------------------------------------
log "docker compose build"
sudo docker compose build --pull

log "docker compose up -d"
sudo docker compose up -d

# 5) Espera saludable --------------------------------------------------------
for i in $(seq 1 60); do
  if curl -fs http://localhost/health >/dev/null; then
    log "Gateway saludable tras $i intentos"
    break
  fi
  sleep 5
done

log "Estado actual"
sudo docker compose ps

PUBLIC_IP=$(curl -fsS http://169.254.169.254/latest/meta-data/public-ipv4 2>/dev/null || echo "<EIP>")
log "Listo en http://$PUBLIC_IP"

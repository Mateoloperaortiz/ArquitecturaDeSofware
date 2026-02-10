#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Uso:
  scripts/publish_wiki.sh [opciones]

Sincroniza archivos *.md de docs/wiki hacia la GitHub Wiki del repositorio.

Opciones:
  -s, --source DIR        Directorio fuente de markdown (default: docs/wiki)
  -r, --remote NAME       Remote git para inferir repo GitHub (default: origin)
  -p, --repo OWNER/REPO   Owner/repo explicito (sobrescribe inferencia)
  -m, --message MSG       Mensaje de commit para la wiki
      --delete-missing    Elimina .md remotos que no existan en source (sync estricto)
      --dry-run           No hace push; muestra commit generado en local temporal
      --no-push           Hace sync y commit local temporal, sin push
  -h, --help              Muestra esta ayuda
EOF
}

log() {
  printf '[wiki-sync] %s\n' "$1"
}

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"
SOURCE_DIR="${ROOT_DIR}/docs/wiki"
REMOTE_NAME="origin"
REPO_SLUG=""
COMMIT_MESSAGE=""
DRY_RUN=0
NO_PUSH=0
DELETE_MISSING=0

while [[ $# -gt 0 ]]; do
  case "$1" in
    -s|--source)
      SOURCE_DIR="$2"
      shift 2
      ;;
    -r|--remote)
      REMOTE_NAME="$2"
      shift 2
      ;;
    -p|--repo)
      REPO_SLUG="$2"
      shift 2
      ;;
    -m|--message)
      COMMIT_MESSAGE="$2"
      shift 2
      ;;
    --dry-run)
      DRY_RUN=1
      NO_PUSH=1
      shift
      ;;
    --delete-missing)
      DELETE_MISSING=1
      shift
      ;;
    --no-push)
      NO_PUSH=1
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      printf 'Opcion no reconocida: %s\n' "$1" >&2
      usage >&2
      exit 1
      ;;
  esac
done

if [[ "${SOURCE_DIR}" != /* ]]; then
  SOURCE_DIR="${PWD}/${SOURCE_DIR}"
fi
SOURCE_DIR="$(cd "${SOURCE_DIR}" && pwd)"

if [[ ! -d "${SOURCE_DIR}" ]]; then
  printf 'No existe el directorio fuente: %s\n' "${SOURCE_DIR}" >&2
  exit 1
fi

if ! compgen -G "${SOURCE_DIR}/*.md" > /dev/null; then
  printf 'No se encontraron archivos .md en: %s\n' "${SOURCE_DIR}" >&2
  exit 1
fi

if [[ -z "${REPO_SLUG}" ]]; then
  REMOTE_URL="$(git -C "${ROOT_DIR}" remote get-url "${REMOTE_NAME}" 2>/dev/null || true)"
  if [[ -z "${REMOTE_URL}" ]]; then
    printf 'No se pudo leer el remote "%s". Usa --repo OWNER/REPO.\n' "${REMOTE_NAME}" >&2
    exit 1
  fi
  REPO_SLUG="$(echo "${REMOTE_URL}" | sed -nE \
    's#^https?://github.com/([^/]+/[^/.]+)(\.git)?/?$#\1#p;
     s#^git@github.com:([^/]+/[^/.]+)(\.git)?$#\1#p;
     s#^ssh://git@github.com/([^/]+/[^/.]+)(\.git)?/?$#\1#p')"
  if [[ -z "${REPO_SLUG}" ]]; then
    printf 'No se pudo inferir owner/repo desde remote: %s\n' "${REMOTE_URL}" >&2
    printf 'Usa --repo OWNER/REPO.\n' >&2
    exit 1
  fi
fi

WIKI_URL="https://github.com/${REPO_SLUG}.wiki.git"
if [[ -z "${COMMIT_MESSAGE}" ]]; then
  COMMIT_MESSAGE="docs(wiki): sync from $(basename "${SOURCE_DIR}") ($(date -u '+%Y-%m-%d %H:%M UTC'))"
fi

TMP_DIR="$(mktemp -d)"
WIKI_DIR="${TMP_DIR}/wiki"
cleanup() {
  rm -rf "${TMP_DIR}"
}
trap cleanup EXIT

log "Repo detectado: ${REPO_SLUG}"
log "Wiki remota: ${WIKI_URL}"
log "Fuente: ${SOURCE_DIR}"

if git ls-remote "${WIKI_URL}" > /dev/null 2>&1; then
  log "Clonando wiki existente..."
  git clone "${WIKI_URL}" "${WIKI_DIR}" > /dev/null 2>&1
else
  log "Wiki sin historial remoto visible; inicializando repo temporal..."
  git init "${WIKI_DIR}" > /dev/null 2>&1
  (
    cd "${WIKI_DIR}"
    git checkout -b master > /dev/null 2>&1 || true
    git remote add origin "${WIKI_URL}"
  )
fi

# Sincroniza solo archivos *.md de primer nivel para evitar tocar assets no documentados.
if [[ "${DELETE_MISSING}" -eq 1 ]]; then
  for wiki_md in "${WIKI_DIR}"/*.md; do
    [[ -e "${wiki_md}" ]] || continue
    base="$(basename "${wiki_md}")"
    if [[ ! -f "${SOURCE_DIR}/${base}" ]]; then
      rm -f "${wiki_md}"
    fi
  done
fi

for src_md in "${SOURCE_DIR}"/*.md; do
  base="$(basename "${src_md}")"
  cp "${src_md}" "${WIKI_DIR}/${base}"
done

(
  cd "${WIKI_DIR}"

  if ! git config user.name > /dev/null 2>&1; then
    printf 'git user.name no configurado. Configuralo antes de publicar.\n' >&2
    exit 1
  fi
  if ! git config user.email > /dev/null 2>&1; then
    printf 'git user.email no configurado. Configuralo antes de publicar.\n' >&2
    exit 1
  fi

  git add -A
  if git diff --cached --quiet; then
    log "No hay cambios para publicar."
    exit 0
  fi

  git commit -m "${COMMIT_MESSAGE}" > /dev/null 2>&1
  short_sha="$(git rev-parse --short HEAD)"
  log "Commit wiki creado: ${short_sha}"

  if [[ "${NO_PUSH}" -eq 1 ]]; then
    if [[ "${DRY_RUN}" -eq 1 ]]; then
      log "Dry-run activo: no se hizo push."
    else
      log "Modo no-push activo: commit generado localmente."
    fi
    git --no-pager show --stat --oneline -1
    exit 0
  fi

  branch="$(git symbolic-ref --short HEAD)"
  git push origin "${branch}" > /dev/null 2>&1
  log "Publicacion completada en branch ${branch}."
  log "URL: https://github.com/${REPO_SLUG}/wiki"
)

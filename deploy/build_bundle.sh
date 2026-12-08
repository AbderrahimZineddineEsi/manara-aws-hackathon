#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="${1:-v1}"
OUT_DIR="${ROOT_DIR}/deploy/dist"
STAGE_DIR="$(mktemp -d)"
ZIP_PATH="${OUT_DIR}/dar-al-oud-${VERSION}.zip"

trap 'rm -rf "${STAGE_DIR}"' EXIT

mkdir -p "${OUT_DIR}"

# Copy untouched store application files (no images/, no .env, no .venv, no .git)
cp "${ROOT_DIR}/dar-al-oud-store/app.py" "${STAGE_DIR}/"
cp "${ROOT_DIR}/dar-al-oud-store/load_data.py" "${STAGE_DIR}/"
cp "${ROOT_DIR}/dar-al-oud-store/store.sql" "${STAGE_DIR}/"
cp -R "${ROOT_DIR}/dar-al-oud-store/templates" "${STAGE_DIR}/"
cp -R "${ROOT_DIR}/dar-al-oud-store/static" "${STAGE_DIR}/"

# Copy Elastic Beanstalk deployment configuration & sidecar workers
cp "${ROOT_DIR}/deploy/Procfile" "${STAGE_DIR}/"
cp "${ROOT_DIR}/deploy/requirements.txt" "${STAGE_DIR}/"
cp -R "${ROOT_DIR}/deploy/.ebextensions" "${STAGE_DIR}/"
if [ -f "${ROOT_DIR}/deploy/notifier.py" ]; then
  cp "${ROOT_DIR}/deploy/notifier.py" "${STAGE_DIR}/"
fi
if [ -f "${ROOT_DIR}/deploy/adviser.py" ]; then
  cp "${ROOT_DIR}/deploy/adviser.py" "${STAGE_DIR}/"
  cp "${ROOT_DIR}/genai/adviser-system-prompt.md" "${STAGE_DIR}/"
  cp "${ROOT_DIR}/genai/adviser-output-schema.json" "${STAGE_DIR}/"
fi
if [ -f "${ROOT_DIR}/deploy/translate_products.py" ]; then
  cp "${ROOT_DIR}/deploy/translate_products.py" "${STAGE_DIR}/"
fi

# Build the zip from inside STAGE_DIR so files sit at the bundle root (including .ebextensions)
rm -f "${ZIP_PATH}"
python3 - "${STAGE_DIR}" "${ZIP_PATH}" <<'PY'
import os, sys, zipfile

stage_dir, zip_path = sys.argv[1], sys.argv[2]
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
    for root, dirs, files in os.walk(stage_dir):
        dirs.sort()
        for name in sorted(files):
            if name == ".DS_Store":
                continue
            full = os.path.join(root, name)
            arc = os.path.relpath(full, stage_dir)
            zf.write(full, arc)

print(f"Built bundle: {zip_path} ({os.path.getsize(zip_path)} bytes)")
with zipfile.ZipFile(zip_path, "r") as zf:
    for info in zf.infolist():
        print(f"  {info.file_size:8d}  {info.filename}")
PY

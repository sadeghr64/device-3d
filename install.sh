#!/usr/bin/env bash
set -euo pipefail

TARGET_DIR="${1:-.}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DEST="${TARGET_DIR}/.agents/skills/device-3d"

mkdir -p "$(dirname "${DEST}")"
rm -rf "${DEST}"
cp -R "${SCRIPT_DIR}/device-3d" "${DEST}"

echo "Installed device-3d skill to: ${DEST}"
echo "Test with: python3 -B \"${DEST}/scripts/test_build.py\" -v"

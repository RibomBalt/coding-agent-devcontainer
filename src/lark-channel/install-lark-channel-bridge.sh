#!/usr/bin/env bash
set -euo pipefail

export PNPM_HOME="${PNPM_HOME:-/usr/local/share/pnpm-global}"
# Correct persisted pnpm settings that still point global binaries at PNPM_HOME.
export PNPM_CONFIG_GLOBAL_BIN_DIR="${PNPM_HOME}/bin"
export PATH="${PNPM_HOME}/bin:${PATH}"

SOURCE_DIR="/usr/local/share/lark-channel-bridge/source"
TEMP_DIR="$(mktemp -d)"
cleanup() {
    rm -rf "${TEMP_DIR}"
}
trap cleanup EXIT

if [ ! -f "${SOURCE_DIR}/package.json" ] || [ ! -f "${SOURCE_DIR}/pnpm-lock.yaml" ]; then
    echo "Lark Channel bridge source or pnpm lockfile is missing" >&2
    exit 1
fi

pnpm config set global-bin-dir "${PNPM_HOME}/bin"
mkdir -p "${HOME}/.lark-channel"
cd "${SOURCE_DIR}"
pnpm install --frozen-lockfile
pnpm build
npm pack --pack-destination "${TEMP_DIR}"

PACKAGE_FILE="$(find "${TEMP_DIR}" -maxdepth 1 -type f -name 'lark-channel-bridge-*.tgz' -print -quit)"
if [ -z "${PACKAGE_FILE}" ]; then
    echo "npm pack did not produce a Lark Channel bridge archive" >&2
    exit 1
fi

pnpm add -g --allow-build=protobufjs "${PACKAGE_FILE}"

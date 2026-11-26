#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
SOURCE="${ROOT}/vendor/lark-coding-agent-bridge"
DESTINATION="${ROOT}/src/lark-channel/vendor/lark-coding-agent-bridge"

if [ ! -f "${SOURCE}/package.json" ]; then
    echo "Lark Channel submodule is missing; initialize it with: git submodule update --init --recursive" >&2
    exit 1
fi

mkdir -p "$(dirname "${DESTINATION}")"
rm -rf "${DESTINATION}"
mkdir -p "${DESTINATION}"
find "${SOURCE}" -mindepth 1 -maxdepth 1 ! -name .git -exec cp -a {} "${DESTINATION}/" \;

for required_file in package.json pnpm-lock.yaml src; do
    if [ ! -e "${DESTINATION}/${required_file}" ]; then
        echo "Staged Lark Channel source is missing ${required_file}" >&2
        exit 1
    fi
done

if find "${DESTINATION}" -name .git -print -quit | grep -q .; then
    echo "Staged Lark Channel source unexpectedly contains Git metadata" >&2
    exit 1
fi

#!/usr/bin/env bash
set -euo pipefail

USERNAME="${_REMOTE_USER:-node}"
USER_HOME="${_REMOTE_USER_HOME:-$(getent passwd "${USERNAME}" | cut -d: -f6)}"
FEATURE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BRIDGE_SOURCE="${FEATURE_DIR}/vendor/lark-coding-agent-bridge"
INSTALL_ROOT="/usr/local/share/lark-channel-bridge"

if [ ! -f "${BRIDGE_SOURCE}/package.json" ]; then
    echo "Lark Channel bridge source is missing from the feature package" >&2
    exit 1
fi

install -d -m 0755 "${INSTALL_ROOT}/source" "/usr/local/bin"
cp -a "${BRIDGE_SOURCE}/." "${INSTALL_ROOT}/source/"
install -m 0755 "${FEATURE_DIR}/install-lark-channel-bridge.sh" \
    /usr/local/bin/install-lark-channel-bridge.sh

install -d -m 0755 "${USER_HOME}/.lark-channel"
chown -R "${USERNAME}:${USERNAME}" "${INSTALL_ROOT}" "${USER_HOME}/.lark-channel"

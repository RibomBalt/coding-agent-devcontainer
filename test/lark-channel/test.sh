#!/usr/bin/env bash
set -euo pipefail

echo "==> Verifying lark-channel feature"

command -v lark-channel-bridge >/dev/null
lark-channel-bridge --help >/dev/null
test -d "${HOME}/.lark-channel"
test -w "${HOME}/.lark-channel"

echo "✓ lark-channel OK"

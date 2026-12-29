#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARGET_SKILLS="$HOME/.agents/skills"
TARGET_MEMORY="$TARGET_SKILLS/_memory"

mkdir -p "$TARGET_SKILLS" "$TARGET_MEMORY"
cp -R "$SCRIPT_DIR/skills/"* "$TARGET_SKILLS/"
cp -R "$SCRIPT_DIR/_memory/"* "$TARGET_MEMORY/"

echo "[OK] Installed Codex skills to: $TARGET_SKILLS"
echo "[OK] Installed experience memory to: $TARGET_MEMORY"
echo "Optional: Copy '$SCRIPT_DIR/AGENTS.md' to '$HOME/.codex/AGENTS.md' (or merge with your existing AGENTS.md)."

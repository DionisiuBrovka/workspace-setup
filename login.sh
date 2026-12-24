#!/usr/bin/env bash
set -euo pipefail
export PATH="$HOME/.local/bin:$HOME/.opencode/bin:$PATH"

case "${1:-github}" in
    codex) codex login status || codex login ;;
    opencode) opencode auth login opencode ;;
    github)
        if ! gh auth status --hostname github.com; then
            gh auth login --hostname github.com --web --git-protocol ssh --skip-ssh-key
        fi
        ;;
    *)
        echo "Доступны github, codex и opencode"
        exit 1
        ;;
esac

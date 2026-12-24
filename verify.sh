#!/usr/bin/env bash
set -uo pipefail
export PATH="$HOME/.local/bin:$HOME/.opencode/bin:$PATH"

missing=()
for command in git gh kitty fastfetch eza yazi hx codex opencode; do
    command -v "$command" >/dev/null || missing+=("$command")
done

echo "Отсутствуют программы: ${missing[*]:-нет}"
if hx --health >/dev/null 2>&1; then
    echo "Helix: диагностика выполнена"
else
    echo "Helix: проверьте hx --health"
fi
if gh auth status --hostname github.com >/dev/null 2>&1; then
    echo "GitHub: вход выполнен"
else
    echo "GitHub: выполните ./setup.sh login"
fi
echo "Ядро: $(uname -r)"
if command -v nvidia-smi >/dev/null && gpu=$(nvidia-smi --query-gpu=name,driver_version --format=csv,noheader 2>/dev/null); then
    echo "NVIDIA: $gpu"
fi
if [[ ${1:-} == -v ]]; then
    hx --health || true
fi

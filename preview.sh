#!/usr/bin/env bash
# Проверяем только пользовательские файлы. Никаких sudo и установки пакетов.
set -euo pipefail
cd "$(dirname "$0")"
preview=$(mktemp -d)
echo "Пример домашней папки: $preview"
mkdir -p "$preview/.config/niri"
export XDG_CACHE_HOME="$preview/.cache"
export GIT_CONFIG_GLOBAL="$preview/.gitconfig"

for run in 1 2; do
    echo "Проход $run из 2"
    ansible-playbook main.yml --tags folders,fonts,theme,git,network \
        -e "home_dir=$preview" \
        -e '{"theme_niri":true,"sites":[],"ssh_hosts":[{"alias":"server","address":"192.0.2.1","user":"demo"}]}' \
        --skip-tags online
done

bash -n "$preview/.bashrc"
python3 - "$preview" <<'PY'
import json, sys, tomllib
from pathlib import Path
config = Path(sys.argv[1]) / ".config"
json.loads((config / "fastfetch/config.jsonc").read_text())
for path in config.rglob("*.toml"):
    tomllib.loads(path.read_text())
PY
echo "Готово. Конфиги можно посмотреть в $preview"

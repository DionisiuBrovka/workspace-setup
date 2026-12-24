#!/usr/bin/env bash
set -euo pipefail

if (( EUID == 0 )); then
    echo 'Запустите setup.sh от обычного пользователя без sudo.' >&2
    exit 1
fi

cd -- "$(dirname -- "$0")"

packages=()
if ! command -v ansible-playbook >/dev/null || ! command -v ansible-galaxy >/dev/null; then
    packages+=(ansible-core)
fi
if ! command -v flatpak >/dev/null; then
    packages+=(flatpak)
fi
if (( ${#packages[@]} )); then
    sudo dnf install -y "${packages[@]}"
fi

collections=$(ansible-galaxy collection list community.general)
if ! grep -q '^community\.general[[:space:]]' <<< "$collections"; then
    ansible-galaxy collection install community.general
fi

exec ansible-playbook main.yml -K "$@"

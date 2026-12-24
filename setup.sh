#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if (( EUID == 0 )); then
    echo "Запустите ./setup.sh от обычного пользователя."
    exit 1
fi

# Интерактивные команды и проверка синтаксиса не требуют установки Ansible.
case "${1:-}" in
    login)   shift; exec ./login.sh "$@" ;;
    preview) exec ./preview.sh ;;
    verify)  shift; exec ./verify.sh "$@" ;;
    check)   exec ansible-playbook main.yml --syntax-check ;;
esac

# Короткая форма: ./setup.sh theme == ./setup.sh --tags theme
if (( $# > 0 )) && [[ $1 != -* ]]; then
    set -- --tags "$@"
fi

case " $* " in
    *" --syntax-check "*|*" --list-tags "*|*" --list-tasks "*|*" --help "*)
        exec ansible-playbook main.yml "$@" ;;
esac

# Первичная установка на чистой Fedora.
if ! command -v ansible-playbook >/dev/null; then
    sudo dnf install -y ansible-core
fi
if ! ansible-galaxy collection list community.general | grep -q '^community.general[[:space:]]'; then
    ansible-galaxy collection install community.general
fi

exec ansible-playbook main.yml -K "$@"

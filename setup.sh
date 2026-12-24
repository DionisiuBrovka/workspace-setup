#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if (( EUID == 0 )); then
    echo "Запустите ./setup.sh от обычного пользователя."
    exit 1
fi

# Вход через браузер требует интерактивного терминала.
if [[ ${1:-} == login ]]; then
    export PATH="$HOME/.local/bin:$HOME/.opencode/bin:$PATH"
    case "${2:-github}" in
        codex) codex login status || codex login ;;
        opencode) opencode auth login opencode ;;
        github)
            if ! gh auth status --hostname github.com; then
                gh auth login --hostname github.com --web --git-protocol ssh --skip-ssh-key
            fi
            ;;
        *) echo "Доступны github, codex и opencode"; exit 1 ;;
    esac
    exit 0
fi

# Проверки и пользовательские настройки запускаются без установки зависимостей.
case "${1:-}" in
    preview) exec ./preview.sh ;;
    check) exec ansible-playbook main.yml --syntax-check ;;
    ai|theme|verify|git|fonts|folders|network|secrets)
        tag=$1
        shift
        exec ansible-playbook main.yml --tags "$tag" "$@"
        ;;
esac

for arg in "$@"; do
    case "$arg" in
        --check|-C) exec ansible-playbook main.yml -K "$@" ;;
        --syntax-check|--list-tags|--list-tasks|--help)
            exec ansible-playbook main.yml "$@"
            ;;
    esac
done

# Первичная установка на чистой Fedora.
if ! command -v ansible-playbook >/dev/null; then
    sudo dnf install -y ansible-core
fi
collections=$(ansible-galaxy collection list community.general)
if ! grep -q '^community.general[[:space:]]' <<< "$collections"; then
    ansible-galaxy collection install community.general
fi

exec ansible-playbook main.yml -K "$@"

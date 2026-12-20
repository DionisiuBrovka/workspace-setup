#!/usr/bin/env bash
# Read-only session diagnostics. Never print window titles or clipboard contents.
set -u
printf 'Ядро %s\n' "$(uname -r)"
for card in /sys/class/drm/card[0-9]*/device/driver; do
    [[ -e "$card" ]] && printf '%s  %s\n' "$card" "$(basename "$(readlink -f "$card")")"
done
for kernel in /usr/lib/modules/*; do
    if version=$(modinfo -k "${kernel##*/}" -F version nvidia 2>/dev/null); then
        printf 'Модуль NVIDIA %s для %s\n' "$version" "${kernel##*/}"
    fi
done
printf 'Ошибок GL_INVALID_VALUE за загрузку  '
journalctl --user -b -t niri -o cat --no-pager | grep -c GL_INVALID_VALUE || true
niri --version
niri validate
printf 'Мониторы и рабочие столы\n'
niri msg -j workspaces | jq -r 'sort_by(.output,.idx)[] | [.output, .idx, .id, .is_focused] | @tsv'
printf 'Комбинации переключения\n'
grep -hE '(WheelScroll|Mod\+([[:alpha:]]+\+)?(Up|Down) )' "$HOME"/.config/niri/*.kdl
for program in waybar mako swayidle wl-paste; do
    printf '%s  ' "$program"
    pgrep -u "$UID" -cx "$program" || true
done
printf 'Активные режимы Mako\n'
makoctl mode
printf 'Состояние таймеров\n'
pgrep -u "$UID" -a -x swayidle || true

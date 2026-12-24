# niri_setup — сеанс Niri

Плейбук: [playbooks/niri_setup.yml](../playbooks/niri_setup.yml)

## Что делает

Добавляет второй сеанс Wayland рядом с GNOME: устанавливает niri, xwayland-satellite, Waybar, Fuzzel, GTKLock, Mako и остальные компоненты, затем применяет профиль из [files/niri/](../files/niri/).

Запускается только с тегом `niri`:

```bash
ansible-playbook main.yml --tags niri -K
```

## Что настраивается

- Профиль сеанса: [files/niri/README.md](../files/niri/README.md) — горячие клавиши, панель, таймеры простоя, проверка и откат.
- Оформление: [files/niri/theme.toml](../files/niri/theme.toml) — цвета, шрифт, прозрачность, радиусы скруглений.
- Мониторы и рабочие столы: `outputs.kdl` и `workspaces.kdl` профиля.

## Диктовка

Здесь пиши изменения профиля, которые нужны: горячие клавиши, оформление, автозапуск, таймеры.
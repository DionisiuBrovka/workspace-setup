![Рабочая станция Fedora 45 · Ansible · GNOME и Niri](docs/workspace.svg)

# Настройка Fedora через Ansible

Сначала обновляются пакеты Fedora и драйверы, затем настраиваются папки, система, ПО и GNOME. **Niri запускается отдельно** тегом `niri` и добавляет второй сеанс рядом с GNOME.

[Быстрый старт](#быстрый-старт) · [Документация плейбуков](docs/README.md) · [Установка Niri](#установка-niri) · [Горячие клавиши](files/niri/README.md#управление) · [Откат](#откат)

| Сценарий | Что изменится | Запуск через `main.yml` |
| --- | --- | --- |
| [Обновления и драйверы](docs/drivers_setup.md) | Обновление RPM, ядра, linux-firmware и Mesa. Для RTX 4060 подключается RPM Fusion NVIDIA при выключенном Secure Boot | По умолчанию |
| [Папки](playbooks/folders_setup.yml) | Создаст стандартные каталоги домашнего каталога с README-описаниями | По умолчанию |
| [Система](playbooks/system_setup.yml) | Часовой пояс, имя компьютера и локаль (если заданы в переменных), firewalld | По умолчанию |
| [ПО](playbooks/software_setup.yml) | Установятся Kitty, eza и yazi с [алиасами](files/bash/eza_bashrc.sh), подключится Flathub и установится OrcaSlicer | По умолчанию |
| [GNOME](playbooks/gnome_setup.yml) | Применит настройки из списка `gnome_settings` | По умолчанию |
| [Niri](playbooks/niri_setup.yml) | Добавится сеанс Wayland с Waybar, Fuzzel, GTKLock, Mako и готовым оформлением | Только с тегом `niri` |

## Быстрый старт

Профиль проверен на Fedora 45 Workstation с GNOME и GDM. Для старта нужны Git, доступ к интернету и права sudo.

```bash
git clone https://github.com/DionisiuBrovka/workspace-setup.git
cd workspace-setup
./setup.sh
```

Запустите `./setup.sh` от обычного пользователя без sudo. Скрипт проверит наличие Ansible, Flatpak и коллекции `community.general`, установит недостающее и запустит `main.yml`. Ansible запросит пароль sudo один раз на весь запуск. При первой установке пакетов через DNF может понадобиться отдельный ввод пароля. Пароль в файл не записывается.

<details>
<summary>Как запустить только один сценарий</summary>

Из корня проекта выполните нужную команду.

```bash
# Обновления и драйверы
./setup.sh --tags drivers

# Папки
ansible-playbook playbooks/folders_setup.yml

# Система
ansible-playbook playbooks/system_setup.yml -K

# ПО
ansible-playbook playbooks/software_setup.yml -K

# GNOME
ansible-playbook playbooks/gnome_setup.yml

# Niri
ansible-playbook playbooks/niri_setup.yml -K
```

</details>

## Установка Niri

В [профиле](files/niri/README.md) уже есть шрифты FiraCode Nerd Font, значки FiraNiri, обои, меню быстрых настроек и скрипты управления сеансом. Для другого компьютера сначала проверьте [мониторы](files/niri/config/niri/outputs.kdl), [рабочие столы](files/niri/config/niri/workspaces.kdl) и [экран блокировки](files/niri/config/gtklock/config.ini). Сейчас они рассчитаны на HDMI-A-1 и DP-2.

> [!IMPORTANT]
> Установщик заменяет управляемые файлы целиком, включая общие для GNOME и Niri настройки Kitty и Foot. Предыдущие версии сохраняются в `~/.local/state/niri-setup/`. Существующий фон сохраняется.

```bash

# Посмотреть изменения
ansible-playbook main.yml --tags niri -K --check --diff

# Установить сеанс и применить профиль
ansible-playbook main.yml --tags niri -K
```

Если при проверке не хватает пакетов, Ansible отложит проверку профиля до их установки. После применения выйдите из сеанса, выберите пользователя и откройте меню с шестерёнкой в GDM. Выберите **Niri**. Там же можно вернуться в **GNOME**.

| Сочетание | Действие |
| --- | --- |
| <kbd>Win</kbd> + <kbd>Enter</kbd> | Открыть Kitty |
| <kbd>Win</kbd> + <kbd>D</kbd> | Найти приложение |
| <kbd>Win</kbd> + <kbd>A</kbd> | Открыть быстрые настройки |
| <kbd>Win</kbd> + <kbd>O</kbd> | Посмотреть все рабочие столы |
| <kbd>Win</kbd> + <kbd>Space</kbd> | Сменить раскладку |
| <kbd>Win</kbd> + <kbd>L</kbd> | Заблокировать сеанс и очистить историю буфера |

[Все сочетания клавиш](files/niri/README.md#управление) · [Параметры темы](files/niri/theme.toml) · [Таймеры простоя](files/niri/config/niri/idle.conf)

Для голосового ввода установите Handy отдельно. В [папке Handy](files/niri/handy/) есть фрагмент настроек и пример автозапуска. Модели и записи в репозиторий не входят.

## Проверка профиля

После установки зависимостей из корня проекта можно проверить конфигурацию, сравнить её с текущей и запустить тесты.

```bash
files/niri/setup.sh check
files/niri/setup.sh diff
python3 -B -m unittest discover -s files/niri/tests
```

## Откат

Сохраните свежие ручные правки перед откатом. Команда восстанавливает файлы последнего применения профиля Niri. Повторный запуск возвращает ещё одну предыдущую версию.

```bash
files/niri/setup.sh rollback
```

Пакеты, шрифты и значки останутся установленными. После отката перезайдите в сеанс.
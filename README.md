# Настройка Fedora Workstation для home-pc

Порядок действий задаёт [main.yml](main.yml). Этапы лежат в [playbooks/](playbooks/), пояснения к ним — в [плане настройки](docs/Организация%20настройки%20системы.md). Предыдущая версия целиком сохранена в [legacy/](legacy/). Новый запуск не вызывает старые плейбуки.

## Проверка без установки

Из корня проекта от обычного пользователя выполните:

```bash
./setup.sh check
./setup.sh preview
```

Первая команда проверяет синтаксис. Вторая дважды создаёт папки, конфиги и шрифты во временной папке, проверяет Bash, JSON и TOML. На втором проходе ожидается `changed=0 failed=0`. Путь к результату появится в терминале. Проверка не подключает флешку, не обращается к домашним устройствам и не устанавливает пакеты.

Для этих команд уже должны быть установлены Ansible, коллекция `community.general`, Git и fontconfig. При необходимости подготовьте их отдельно:

```bash
sudo dnf install ansible-core git fontconfig
ansible-galaxy collection install community.general
```

## Личные настройки

Общие параметры и список программ лежат в [settings.yml](settings.yml). Для личных значений создайте в корне `local.yml`. Git его игнорирует. Оставьте только нужные строки и замените примеры своими значениями.

```yaml
computer_name: home-pc
git_name: "Имя Фамилия"
git_email: "name@example.org"
ssh_hosts:
  - {alias: server, address: 192.168.1.10, user: admin}
  - {alias: router, address: 192.168.1.1, user: admin}
```

Без имени и почты существующие данные Git сохранятся.

## Флешка secrets_vault

Откройте доверенную флешку в файловом менеджере. Скрипт ищет `/run/media/$USER/secrets_vault/workspace-setup/`. Если путь другой, измените `vault_dir` в [settings.yml](settings.yml).

В папке `workspace-setup` на флешке есть инструкция `README.md`. Замените `CHANGE_ME` в нужном комплекте. Отсутствующие, пустые и незаполненные комплекты пропускаются независимо. При конфликте с установленным файлом импорт остановится. Заполненные ключи храните на зашифрованном носителе.

| Папка | Что заполнить |
|---|---|
| `opencode/` | В `opencode.json` укажите адреса модели и MCP. В `knorina-llm.key` и `knorina-tools.key` вставьте по одному ключу без `Bearer`. |
| `ssh/` | Замените `home-pc` и `home-pc.pub` парой ключей. В `known_hosts` укажите проверенные ключи устройств или оставьте комментарии. |

## Применение настроек

```bash
./setup.sh -e @local.yml
./setup.sh login
./setup.sh verify
```

Если личного файла нет, запускайте `./setup.sh` без `-e @local.yml`. Полный запуск устанавливает недостающие зависимости, запрашивает sudo, обновляет Fedora, меняет hostname и применяет конфиги. Для RTX 4060 установка драйвера зависит от Secure Boot. После обновления ядра перезагрузитесь и проверьте `uname -r` и `nvidia-smi`.

Вход в GitHub вынесен в отдельную команду для подтверждения через браузер. Публичный ключ для Git по SSH должен быть добавлен в аккаунт GitHub. Для домашнего сервера и роутера используйте `ssh server` и `ssh router`.

| Команда | Что делает |
|---|---|
| `./setup.sh --list-tags` | Показывает доступные этапы |
| `./setup.sh --tags drivers` | Проверяет зеркала, обновляет Fedora и драйверы |
| `./setup.sh --tags packages,flatpak` | Устанавливает программы, подключает Flathub |
| `./setup.sh secrets` | Импортирует SSH и OpenCode с флешки |
| `./setup.sh network -e @local.yml` | Настраивает SSH и проверяет сеть |
| `./setup.sh git -e @local.yml` | Обновляет настройки Git |
| `./setup.sh folders` | Создаёт домашние папки и недостающие README.md |
| `./setup.sh ai` | Устанавливает недостающие Codex CLI и OpenCode, проверяет запуск и импортирует профиль OpenCode |
| `./setup.sh fonts` | Устанавливает шрифты |
| `./setup.sh theme` | Обновляет конфиги и алиасы |
| `./setup.sh verify -v` | Показывает диагностику, включая Helix |

## Как менять список папок

Добавьте строку в [vars/folders.yml](vars/folders.yml) по образцу `  Notes: "Личные заметки."` и выполните `./setup.sh folders`. Для вложенных папок укажите путь вроде `Projects/Experiments`.

Шаг запускается и при полной настройке. Описание попадает в новый README.md через [шаблон](templates/folder-readme.md.j2). Существующие README.md сохраняются, даже если описание изменилось. Удаление строки из списка оставляет папку и её содержимое на диске.

## Как менять оформление

По умолчанию используется Adwaita Dark с зелёным акцентом. Этап `theme` задаёт в GNOME `prefer-dark` и `green`. Для приложений в палитре разделены заливка `accent` и светлый текст `accent_text`. Команда `preview` пропускает настройки сеанса.

Правьте [палитру](themes/foo.yml) и [шаблоны](templates/), затем выполните `./setup.sh theme` и перезапустите приложения. Алиасы появятся в новом Bash.

Ansible полностью генерирует конфиги Fastfetch и Yazi, файлы темы Helix и Kitty. Изменяемые файлы шаблонов сохраняются рядом с резервной копией с датой. В основной конфиг Helix добавляется выбор темы, в Kitty — подключение файла, в Bash и SSH — помеченные блоки.

Для уже установленного профиля Niri из этого проекта укажите `theme_niri: true` в `local.yml` и выполните `./setup.sh theme -e @local.yml`. Это заменит `layout.kdl`, `style.css`, `fuzzel.ini` и `mako.conf` с резервными копиями. Установка самого сеанса Niri и настройка GNOME остались в архиве.

## Codex CLI и OpenCode

Выполните `./setup.sh ai`. Этап входит и в полную установку. Он устанавливает недостающие [Codex](https://developers.openai.com/codex/cli/) и [OpenCode](https://opencode.ai/docs/), затем подключает профиль Knorina с флешки. Файлы в `~/.config/opencode/` получают права `0600`.

Для входа через браузер выполните команды по очереди.

```bash
./setup.sh login codex
./setup.sh login opencode
```

[Codex](https://developers.openai.com/codex/auth/) проверит текущий вход. Для [OpenCode Console](https://opencode.ai/docs/cli/providers/) выберите вход через браузер, если CLI предложит несколько способов. После импорта перезапустите OpenCode и проверьте `knorina/deep` через `/models`, инструменты через `opencode mcp list`.

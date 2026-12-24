# gnome_setup — настройки GNOME

Плейбук: [playbooks/gnome_setup.yml](../playbooks/gnome_setup.yml)

## Что делает

Применяет настройки GNOME через dconf (модуль `community.general.dconf`). Список хранится в переменной `gnome_settings`: пары «полный ключ — значение» в формате GVariant.

## Текущее состояние

Список пуст: плейбук пока ничего не меняет.

## Диктовка

Напиши нужные настройки ниже. Примеры:

- Тёмная тема: `org.gnome.desktop.interface color-scheme` = `prefer-dark`
- Процент заряда батареи: `org.gnome.desktop.interface show-battery-percentage` = `true`
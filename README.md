# krunner-recent: recently launched apps in KRunner

[Русская версия](README.ru.md)

A KRunner plugin for KDE Plasma 6. Type a backtick (`` ` ``) and the first section lists your recent
applications, newest first. `` ` tel `` keeps only those with "tel" in the name. On a Russian layout
the same key, `ё`, works too.

It is similar to how PowerToys Run and Command Palette on Windows show recent items right away.

- English and Russian, following the system language.
- No root needed: it installs for the current user.
- The list comes from Plasma's own usage database (kactivitymanagerd), the same source as "Recent" in
  the application menu. The database is opened read-only.

## Install

```sh
git clone https://github.com/Roman-breaks-everything/krunner-recent.git
cd krunner-recent
./install.sh
```

The files go into `~/.local/share`. The installer puts the plugin first among KRunner's favorite
plugins, so that recent apps come on top. It starts by itself over D-Bus on the first query and exits
after 10 minutes without queries.

Requirements: Plasma 6, `python3`, `dbus-python`, `python3-gobject` (Fedora KDE has them out of the
box), `kioclient`.

## Uninstall

```sh
./uninstall.sh
```

## Why a key and not an empty KRunner

KRunner doesn't pass an empty query to plugins, so the list can't appear the moment KRunner opens.
Checked on Plasma 6.8.4, both in the normal mode and in single-plugin mode.

## Files

- `recent_runner.py`: the plugin (D-Bus, `org.kde.krunner1` interface);
- `roman-recent.desktop`: the plugin description for KRunner;
- `install.sh`, `uninstall.sh`.

## License

[MIT](LICENSE)

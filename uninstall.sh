#!/bin/sh
# Удаление модуля KRunner «Недавние программы».
data=${XDG_DATA_HOME:-$HOME/.local/share}
pkill -f "^/usr/bin/python3 $data/krunner-recent/recent_runner" 2>/dev/null || true
rm -f "$data/krunner/dbusplugins/roman-recent.desktop" "$data/dbus-1/services/org.roman.RecentRunner.service"
rm -rf "$data/krunner-recent"
fav=$(kreadconfig6 --file krunnerrc --group Plugins --group Favorites --key plugins)
new=$(printf '%s' "$fav" | tr ',' '\n' | grep -vx roman_recent | paste -sd, -)
kwriteconfig6 --file krunnerrc --group Plugins --group Favorites --key plugins "$new"
kquitapp6 krunner >/dev/null 2>&1 || true
echo "Удалено."

#!/bin/sh
# Установка модуля KRunner «Недавние программы» для текущего пользователя (без root).
set -e
here=$(cd "$(dirname "$0")" && pwd)
data=${XDG_DATA_HOME:-$HOME/.local/share}

install -Dm755 "$here/recent_runner.py" "$data/krunner-recent/recent_runner.py"
install -Dm644 "$here/roman-recent.desktop" "$data/krunner/dbusplugins/roman-recent.desktop"
mkdir -p "$data/dbus-1/services"
cat > "$data/dbus-1/services/org.roman.RecentRunner.service" <<SERVICE
[D-BUS Service]
Name=org.roman.RecentRunner
Exec=/usr/bin/python3 $data/krunner-recent/recent_runner.py
SERVICE

# Недавние — первым разделом KRunner (избранные модули идут сверху в заданном порядке).
fav=$(kreadconfig6 --file krunnerrc --group Plugins --group Favorites --key plugins)
case ",$fav," in
  *,roman_recent,*) ;;
  *) kwriteconfig6 --file krunnerrc --group Plugins --group Favorites --key plugins "roman_recent,${fav:-krunner_services}" ;;
esac

# Старый процесс модуля и KRunner перезапустятся при следующем запросе.
pkill -f "^/usr/bin/python3 $data/krunner-recent/recent_runner" 2>/dev/null || true
kquitapp6 krunner >/dev/null 2>&1 || true
echo "Готово: в KRunner наберите \` или ё."

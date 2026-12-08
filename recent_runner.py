#!/usr/bin/env python3
"""Модуль KRunner «Недавние программы» (D-Bus runner, org.kde.krunner1).

Набираешь «`» (или «ё» — та же клавиша в русской раскладке) — KRunner показывает последние
запущенные программы, самые свежие сверху. «` tel» — только недавние, где в названии есть «tel».

Откуда список: база использования Plasma (kactivitymanagerd) — та же, из которой меню приложений
берёт «Недавние». Читается только на чтение, при каждом запросе (это доли миллисекунды).

Почему по слову, а не сразу при открытии KRunner: KRunner не передаёт модулям пустую строку
(проверено 08.12.2026 на Plasma 6.8.4, в обычном режиме и в режиме одного модуля).
"""
import configparser
import os
import sqlite3
import subprocess

import dbus
import dbus.service
from dbus.mainloop.glib import DBusGMainLoop
from gi.repository import GLib

TRIGGERS = ("`", "ё")


def ui_languages():
    """Языки интерфейса по порядку предпочтения: из LANGUAGE, LC_ALL, LC_MESSAGES, LANG (как у gettext)."""
    out = []
    for var in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        for v in os.environ.get(var, "").split(":"):
            v = v.split(".")[0].split("@")[0]
            if v and v not in ("C", "POSIX"):
                out += [v, v.split("_")[0]]
    return list(dict.fromkeys(out))


LANGS = ui_languages()
# Подпись под каждой программой: по-русски на русской системе, иначе по-английски.
SUBTEXT = "недавно запускали" if LANGS and LANGS[0].startswith("ru") else "recently used"
LIMIT = 12
DB = os.path.expanduser("~/.local/share/kactivitymanagerd/resources/database")
IFACE = "org.kde.krunner1"
# Сколько секунд без запросов модуль живёт, потом выходит (D-Bus запустит его снова при следующем запросе).
IDLE_EXIT = 600


def app_dirs():
    home = os.path.expanduser("~")
    dirs = [os.environ.get("XDG_DATA_HOME", f"{home}/.local/share")]
    dirs += os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":")
    dirs += [f"{home}/.local/share/flatpak/exports/share", "/var/lib/flatpak/exports/share"]
    seen, out = set(), []
    for d in dirs:
        p = os.path.join(d, "applications")
        if p not in seen and os.path.isdir(p):
            seen.add(p)
            out.append(p)
    return out


def desktop_entry(desktop_id):
    """(название, значок, путь) по имени .desktop-файла; None — файла нет или он скрыт."""
    for d in app_dirs():
        path = os.path.join(d, desktop_id)
        if not os.path.isfile(path):
            continue
        cp = configparser.ConfigParser(interpolation=None, strict=False)
        cp.optionxform = str
        try:
            cp.read(path, encoding="utf-8")
            e = cp["Desktop Entry"]
        except Exception:
            return None
        if e.get("NoDisplay", "false").lower() == "true" or e.get("Hidden", "false").lower() == "true":
            return None
        name = next((e[f"Name[{l}]"] for l in LANGS if f"Name[{l}]" in e), None) or e.get("Name") or desktop_id
        return name, e.get("Icon", "application-x-executable"), path
    return None


def recent_apps():
    """Недавние программы: [(desktop_id, название, значок)], самые свежие первыми."""
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True, timeout=1)
    try:
        rows = con.execute(
            "SELECT targettedResource, MAX(lastUpdate) AS t FROM ResourceScoreCache "
            "WHERE targettedResource LIKE 'applications:%' GROUP BY targettedResource ORDER BY t DESC LIMIT 60"
        ).fetchall()
    finally:
        con.close()
    out = []
    for res, _ in rows:
        desktop_id = res.split(":", 1)[1]
        entry = desktop_entry(desktop_id)
        if entry:
            out.append((desktop_id, entry[0], entry[1]))
    return out


class Runner(dbus.service.Object):
    def __init__(self, bus):
        super().__init__(bus, "/runner")
        self.idle = None
        self.touch()

    def touch(self):
        if self.idle:
            GLib.source_remove(self.idle)
        self.idle = GLib.timeout_add_seconds(IDLE_EXIT, loop.quit)

    @dbus.service.method(IFACE, in_signature="s", out_signature="a(sssida{sv})")
    def Match(self, query):
        self.touch()
        q = query.strip()
        word, _, rest = q.partition(" ")
        if word.lower() not in TRIGGERS:
            return []
        rest = rest.strip().lower()
        try:
            apps = recent_apps()
        except sqlite3.Error:
            return []
        if rest:
            apps = [a for a in apps if rest in a[1].lower() or rest in a[0].lower()]
        res = []
        for i, (desktop_id, name, icon) in enumerate(apps[:LIMIT]):
            # Тип 100 — точное совпадение; релевантность убывает, чтобы KRunner сохранил порядок «свежие сверху».
            res.append((desktop_id, name, icon, 100, 1.0 - i * 0.01, {"subtext": SUBTEXT}))
        return res

    @dbus.service.method(IFACE, out_signature="a(sss)")
    def Actions(self):
        return []

    @dbus.service.method(IFACE, in_signature="ss")
    def Run(self, match_id, action_id):
        self.touch()
        entry = desktop_entry(match_id)
        if not entry:
            return
        # kioclient exec запускает .desktop как меню Plasma (kstart --application на Plasma 6.8.4 зависал
        # и программу не открывал). Через двойной fork, чтобы не оставлять процессов-зомби.
        subprocess.Popen(["sh", "-c", 'kioclient exec "$1" >/dev/null 2>&1 &', "sh", entry[2]],
                         start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).wait()

    @dbus.service.method(IFACE)
    def Teardown(self):
        pass


if __name__ == "__main__":
    DBusGMainLoop(set_as_default=True)
    bus = dbus.SessionBus()
    name = dbus.service.BusName("org.roman.RecentRunner", bus)
    loop = GLib.MainLoop()
    Runner(bus)
    loop.run()

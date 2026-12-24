"""Интерактивный редактор настроек madVR Build 210 через локальный AutoNet."""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import multiprocessing
import os
import re
import sys
import textwrap
import threading
import time
from datetime import datetime
from importlib.resources import files
from pathlib import Path

import madvr_autonet as net
from madvr_autonet import _codec as fmt
from madvr_autonet.model import _text

BACKUPS = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "madVR-AutoNet-Backups"
GUIDE = "MADVR_AUTONET_SETTINGS.md"
GROUPS = {
    "devices": "Дисплеи",
    "rendering": "Рендеринг",
    "processing": "Обработка",
    "scalingParent": "Масштабирование",
    "config": "Конфигурация",
}


def descriptions():
    try:
        text = files("madvr_autonet.docs").joinpath(GUIDE).read_text(encoding="utf-8")
    except ModuleNotFoundError:
        text = (Path(__file__).resolve().parents[1] / "docs" / GUIDE).read_text(encoding="utf-8")
    return dict(re.findall(r"^\| `(\w+)` \| ([^|]+?) \| `(?:integer|boolean|string|binary)`", text, re.M))


def printable(value):
    return (
        json.dumps(value, ensure_ascii=False)
        if not isinstance(value, str)
        else "".join(c if c.isprintable() else " " for c in value) or '""'
    )


def parent(path):
    return path.rsplit("/", 1)[0]


def describe(path, record, *, full=False):
    props = record["props"]
    result = {"path": path, "type": record["type"], "name": record["name"]}
    if record["type"] == "binary" or "raw_hex" in props:
        raw = props.get("raw_hex", props.get("value"))
        result["bytes"] = len(raw) // 2
        if full:
            result["hex"] = raw
    else:
        for key in ("value", "default", "range"):
            if key in props:
                result[key] = props[key]
    return result


class BrowserSession:
    """Keep navigation metadata, but use the same client and write rules as the Python API."""

    def __init__(self, client):
        self.client = client
        self.demo = client.renderer.simulated
        self.player = client.renderer.player
        self.monitor = client.renderer.monitor
        self.refresh()

    @property
    def undo(self):
        return self.client.undo_changes

    def refresh(self):
        self.accept(self.client.read())

    def accept(self, snapshot):
        self.snapshot = snapshot
        # Folder names and identification flags are not part of the flat Setting list.
        root = fmt.parse_settings(snapshot._raw)["root"]
        self.root = "/" + root["id"]
        self.nodes: dict[str, dict] = {}
        self.children: dict[str, list[str]] = {}
        self.values = {}
        self.locked = {}
        self.target = snapshot.target.path if snapshot.target else None
        self.focus = self.target
        if not self.focus:
            matches = [d.path for d in snapshot.displays if d.name == self.monitor and d.active]
            if len(matches) == 1:
                self.focus = matches[0]
        self.readonly = (
            self.client.read_only or not self.target or self.client.renderer.version != "0.92.17.0"
        )
        if snapshot.target_issue:
            self.reason = "Не удалось подтвердить экран. Только чтение. L: подробности."
        elif self.readonly:
            self.reason = "Только чтение. H: яркость HDR, /: поиск, F1: помощь."
        else:
            self.reason = ""
        for path, row in fmt.walk(root):
            if path not in self.nodes:
                self.children.setdefault(parent(path), []).append(path)
            self.nodes[path] = row
            if "folders" in row:
                self.children.setdefault(path, [])
        for item in snapshot.settings:
            if self.reason or item.read_only_reason:
                self.locked[item.path] = self.reason or item.read_only_reason
            else:
                self.values[item.path] = item.value

    def stage(self, draft, path, text):
        if path not in self.values:
            raise ValueError(self.locked.get(path, "Выберите редактируемое поле"))
        value, _ = fmt._scalar(self.nodes[path], text)
        if value == self.values[path]:
            draft.pop(path, None)
        else:
            draft[path] = value


def short(value, width):
    from prompt_toolkit.utils import get_cwidth

    if value == "":
        return ""
    text = printable(value)
    if get_cwidth(text) <= width:
        return text
    n = 0
    for i, char in enumerate(text):
        n += get_cwidth(char)
        if n >= width:
            return text[:i] + "…"
    return text


def fit(value, width):
    from prompt_toolkit.utils import get_cwidth

    s = short(value, width)
    return s + " " * max(0, width - get_cwidth(s))


THEME = {
    "": "bg:#101c28 #d4e3ef",
    "top": "bg:#1a3346 #eaf3fa bold",
    "live": "bg:#65e2be #0a3030 bold",
    "demo": "bg:#ffd185 #402a0c bold",
    "crumb": "bg:#192c3c #9dddea",
    "accent": "#72e2c5 bold",
    "dim": "#91aabc",
    "choice": "bg:#245167 #f9feff bold",
    "warn": "#ffcb78 bold",
    "error": "#ff9589 bold",
    "bottom": "bg:#1c354a #e1eff9",
    "rule": "#395264",
    "folder": "#97c8f7 bold",
    "title": "#f6faff bold",
}


class Browser:
    def __init__(self, session, *, input=None, output=None):
        from prompt_toolkit import Application
        from prompt_toolkit.key_binding import KeyBindings
        from prompt_toolkit.layout import Layout, Window
        from prompt_toolkit.layout.controls import FormattedTextControl
        from prompt_toolkit.styles import Style

        self.s = session
        self.desc = descriptions()
        self.cwd = session.root
        self.items = session.children[self.cwd]
        self.pos = self.offset = self.scroll = 0
        self.mode = self.previous = "browse"
        self.draft = {}
        self.query = self.text = ""
        self.confirm = None
        self.busy = self.blocked = False
        self.cancel = threading.Event()
        self.deadline = 0
        self.logs = [session.reason] if session.reason else []
        if session.snapshot.target_issue:
            self.logs.append(session.snapshot.target_issue)
        self.message = session.reason or (
            "Учебный режим. H: открыть HDR, F1: помощь. Плеер не нужен."
            if session.demo
            else "Реальный madVR. Enter: в черновик. Запись только после подтверждения."
        )
        self.error = False
        keys = KeyBindings()
        for key in (
            "up",
            "down",
            "left",
            "right",
            "enter",
            "backspace",
            "escape",
            "pageup",
            "pagedown",
            "home",
            "end",
            "f1",
            "f5",
            "tab",
            "delete",
            "c-c",
            "c-d",
            "c-u",
        ):
            keys.add(key)(lambda event, key=key: self.key(key))
        keys.add("<any>")(lambda event: self.key(event.data))
        ctrl = FormattedTextControl(self.paint, focusable=True, show_cursor=False)
        self.app: Application[None] = Application(
            layout=Layout(Window(ctrl, wrap_lines=False)),
            full_screen=True,
            key_bindings=keys,
            style=Style.from_dict(THEME),
            input=input,
            output=output,
            refresh_interval=0.25,
            mouse_support=False,
        )
        self.app.ttimeoutlen = 0.08

    @property
    def selected(self):
        return self.items[self.pos] if self.items else None

    def notice(self, text="", error=False):
        self.message, self.error = text, error

    def jump(self, path, select=None):
        if path not in self.s.children:
            self.notice("У этого дисплея нет такого раздела.", True)
            return
        self.mode, self.cwd = "browse", path
        self.items = self.s.children[path]
        self.pos = self.items.index(select) if select in self.items else 0
        self.offset = self.scroll = 0
        self.query = ""
        self.notice()

    def search(self):
        self.mode = "search"
        self.pos = self.scroll = self.offset = 0
        needle = self.query.casefold()
        self.items = [
            path
            for path, r in self.s.nodes.items()
            if "folders" not in r
            and needle in " ".join((path, r["name"], self.desc.get(r["id"], ""))).casefold()
        ]
        self.items.sort(
            key=lambda p: (
                self.s.nodes[p]["id"].casefold() != needle,
                not (self.s.focus and p.startswith(self.s.focus + "/")),
            )
        )

    def export(self):
        path = self.selected
        if not path or path in self.s.children:
            self.notice("Для экспорта выберите поле.", True)
            return
        record = describe(path, self.s.nodes[path], full=True)
        record.update(revision=self.s.snapshot.revision, description=self.desc.get(self.s.nodes[path]["id"]))
        if path in self.draft:
            record["draft"] = self.draft[path]
        file = Path.cwd() / datetime.now().strftime("madvr_field_%Y%m%d_%H%M%S_%f.json")
        try:
            with file.open("x", encoding="utf-8") as stream:
                json.dump(record, stream, ensure_ascii=False, indent=2)
        except OSError as exc:
            self.notice(str(exc), True)
            return
        self.logs.append(str(file))
        self.notice("JSON: " + str(file))

    def open(self):
        path = self.selected
        if not path:
            return
        if path in self.s.children:
            self.jump(path)
        elif self.mode in ("search", "draft"):
            self.jump(parent(path), path)
        elif path in self.s.values:
            self.mode = "edit"
            self.text = _text(self.draft.get(path, self.s.values[path]))
            self.replace = True
            row = self.s.nodes[path]
            self.options = {
                "boolean": ["false", "true"],
                "string": row["props"].get("range", "").split("|"),
            }.get(row["type"])
            self.scroll = 0
            self.notice()
        else:
            self.notice(self.s.locked.get(path, "Только чтение"), True)

    def edit_key(self, key):
        if key in ("escape", "c-c"):
            self.mode = "browse"
            self.notice("Ввод отменён.")
        elif key == "enter":
            try:
                self.s.stage(self.draft, self.selected, self.text)
            except ValueError as exc:
                self.notice(str(exc), True)
                return
            self.mode = "browse"
            self.notice("Черновик обновлён. Ничего не отправлено.")
        elif self.options:
            if key in ("up", "left", "down", "right", " ", "home", "end"):
                index = self.options.index(self.text) + (-1 if key in ("up", "left") else 1)
                self.text = self.options[{"home": 0, "end": -1}.get(key, index % len(self.options))]
        elif key in ("up", "down", "left", "right"):
            if self.text.lstrip("-").isdigit():
                self.text = str(int(self.text) + (1 if key in ("up", "right") else -1))
            self.replace = False
        elif key in ("backspace", "c-u", "delete"):
            self.text = self.text[:-1] if key == "backspace" else ""
            self.replace = False
        elif len(key) == 1 and key in "0123456789-":
            current = "" if self.replace else self.text
            if len(current) < 11 and (key != "-" or not current):
                self.text = current + key
                self.replace = False

    def request(self, action):
        if self.blocked and action not in ("refresh", "quit", "discard"):
            self.notice("Перед дальнейшей записью обновите данные: F5.", True)
        elif action in ("test", "apply", "discard") and not self.draft:
            self.notice("Черновик пуст.")
        elif action == "undo" and (self.draft or not self.s.undo):
            self.notice(
                "Сначала очистите черновик." if self.draft else "В этом сеансе нет записи для отката."
            )
        elif action == "refresh" and not self.draft:
            self.launch(action)
        elif action == "quit" and not self.draft and not self.s.undo:
            self.app.exit()
        else:
            self.confirm = action
            self.scroll = 0
            self.notice()

    def key(self, key):
        if self.busy:
            if key in ("escape", "c-c", "c-d"):
                self.cancel.set()
            return
        size = self.app.output.get_size()
        if size.rows < 16 or size.columns < 69:
            if key in ("q", "Q", "c-d"):
                self.request("quit")
            elif self.confirm == "quit" and key in ("y", "Y"):
                self.app.exit()
            elif key in ("escape", "c-c", "n", "N"):
                self.confirm = None
            return
        if self.confirm:
            if key in ("escape", "n", "N", "c-c"):
                self.confirm = None
                self.scroll = 0
                self.notice("Отменено.")
            elif key in ("y", "Y"):
                action, self.confirm = self.confirm, None
                self.scroll = 0
                if action == "quit":
                    self.app.exit()
                elif action == "discard":
                    self.draft.clear()
                    self.jump(self.cwd, self.selected)
                else:
                    self.launch(action)
            elif key in ("up", "down"):
                self.scroll = max(0, self.scroll + (1 if key == "down" else -1))
            return
        if self.mode == "edit":
            self.edit_key(key)
            return
        if self.mode in ("help", "log"):
            if key in ("up", "down"):
                self.scroll = max(0, self.scroll + (1 if key == "down" else -1))
            else:
                self.mode = self.previous
                self.scroll = 0
            return
        if key == "c-d":
            self.request("quit")
        elif key in ("up", "down", "pageup", "pagedown", "home", "end"):
            page = max(1, self.app.output.get_size().rows - 8)
            step = {"up": -1, "down": 1, "pageup": -page, "pagedown": page}.get(key, 0)
            pos = {"home": 0, "end": len(self.items) - 1}.get(key, self.pos + step)
            self.pos, self.scroll = max(0, min(pos, len(self.items) - 1)), 0
        elif key in ("enter", "right"):
            self.open()
        elif key in ("escape", "c-c", "left") or (key == "backspace" and self.mode != "search"):
            if self.mode != "browse":
                self.jump(self.cwd, self.selected)
            elif self.cwd != self.s.root:
                self.jump(parent(self.cwd), self.cwd)
            elif key in ("escape", "c-c"):
                self.request("quit")
        elif self.mode == "search":
            if key == "backspace":
                self.query = self.query[:-1]
            elif key == "c-u":
                self.query = ""
            elif len(key) == 1 and key.isprintable():
                self.query += key
            self.search()
        elif key.lower() == "e":
            self.export()
        elif key.lower() in ("f1", "?", "l"):
            self.previous = self.mode
            self.mode, self.scroll = ("log" if key.lower() == "l" else "help"), 0
        elif key == "/":
            self.query = ""
            self.notice()
            self.search()
        elif key.lower() == "h":
            self.jump((self.s.focus or "") + "/hdr")
        elif key.lower() == "g":
            self.jump(self.s.root)
        elif key == "tab":
            self.scroll += max(1, self.app.output.get_size().rows - 11)
        elif key.lower() == "d":
            if self.mode == "draft":
                self.jump(self.cwd, self.selected)
            elif self.draft:
                self.mode = "draft"
                self.items = list(self.draft)
                self.pos = self.offset = self.scroll = 0
                self.notice()
            else:
                self.notice("Черновик пуст.")
        elif key == "delete" and self.selected in self.draft:
            del self.draft[self.selected]
            if self.mode == "draft":
                self.jump(self.cwd)
            self.notice("Правка удалена из черновика.")
        else:
            action = {
                "f5": "refresh",
                "r": "refresh",
                "a": "apply",
                "t": "test",
                "u": "undo",
                "q": "quit",
                "x": "discard",
            }.get(key.lower())
            if action:
                self.request(action)

    def launch(self, action):
        self.busy = True
        self.operation = action
        self.cancel.clear()
        self.deadline = 0
        self.app.create_background_task(self.perform(action))

    def hold(self, seconds):
        self.deadline = time.monotonic() + seconds
        self.cancel.wait(seconds)
        self.deadline = 0

    def execute(self, action):
        session = self.s
        client = session.client
        if action == "refresh":
            session.refresh()
        elif action == "undo":
            session.accept(client.undo())
        else:
            changes = dict(self.draft)
            before = session.snapshot
            if action == "test":
                with client.temporary(changes, snapshot=before) as trial:
                    self.logs.append(f"Проба: ревизия {trial.revision}, полей: {len(changes)}")
                    if client.last_backup:
                        self.logs.append(str(client.last_backup))
                    self.hold(10)
                session.refresh()
            else:
                session.accept(client.apply(changes, snapshot=before))
        self.logs.append(f"{action}: ревизия {session.snapshot.revision}")
        if session.reason:
            self.logs.append(session.reason)
        if session.snapshot.target_issue:
            self.logs.append(session.snapshot.target_issue)

    async def perform(self, action):
        try:
            await asyncio.to_thread(self.execute, action)
        except Exception as exc:
            self.blocked = True
            self.logs.append(str(exc))
            self.notice("Проверьте состояние: F5. Журнал: L. " + str(exc), True)
        else:
            self.blocked = False
            self.draft.clear()
            self.jump(self.cwd if self.cwd in self.s.children else self.s.root, self.selected)
            self.notice(
                {
                    "refresh": self.s.reason or "Снимок обновлён.",
                    "undo": "Откат подтверждён.",
                    "test": "Проба завершена. Исходные значения проверены.",
                    "apply": "Применено. U: вернуть предыдущие значения.",
                }[action]
            )
        finally:
            if action != "refresh" and self.s.client.last_backup:
                self.logs.append(str(self.s.client.last_backup))
            self.busy = False
            self.app.invalidate()

    def card(self, path):
        s = self.s
        if not path:
            return [("dim", "Нет совпадений")]
        row = s.nodes[path]
        parts = [("title", row["id"])]
        if self.mode == "edit":
            parts += [
                ("warn", "Новое: " + self.text + " ▏"),
                ("dim", "← →  Выбор варианта" if self.options else "Введите число или нажмите ↑ ↓"),
            ]
        parts += [("dim", path), ("", "")]
        if "folders" in row:
            parts += [
                ("accent", GROUPS.get(row["id"], row["name"])),
                ("", f"Подразделы: {len(row['folders'])}   Поля: {len(row['values'])}"),
                ("dim", f"Всего параметров: {sum('folders' not in v for _, v in fmt.walk(row))}"),
            ]
            if path == s.target:
                parts.append(("accent", "Активный дисплей"))
            for k in ("active", "render_target", "device_type", "id_type"):
                if k in row["props"]:
                    parts.append(("", k + ": " + printable(row["props"][k])))
            return parts + [("", ""), ("dim", "Enter  Открыть раздел")]
        props = row["props"]
        parts += [("", self.desc.get(row["id"], row["name"])), ("", ""), ("dim", "Тип: " + row["type"])]
        if row["type"] == "binary" or "raw_hex" in props:
            raw = props.get("raw_hex", props.get("value", ""))
            parts += [
                ("accent", f"Размер: {len(raw) // 2} Б"),
                ("", raw[:96] + ("…" if len(raw) > 96 else "")),
            ]
        else:
            parts.append(("accent", "В снимке: " + printable(props["value"])))
            if path in self.draft:
                parts.append(("warn", "Черновик: " + printable(self.draft[path])))
            parts.append(("", "По умолчанию: " + printable(props["default"])))
            if props.get("range"):
                parts.append(("dim", "Допустимо: " + props["range"].replace("|", " · ")))
        parts += [("", ""), ("dim", s.locked[path]) if path in s.locked else ("accent", "Можно изменить")]
        return parts

    def modal(self):
        if self.confirm:
            action = self.confirm
            title = {
                "apply": "Применить и сохранить?",
                "test": "Проверить 10 секунд и вернуть?",
                "undo": "Откатить последнее применение?",
                "refresh": "Стереть черновик и перечитать?",
                "discard": "Стереть черновик?",
                "quit": "Выйти? Черновик будет потерян.",
            }[action]
            rows = [
                ("title", title),
                ("dim", f"{self.s.monitor}   /   {self.s.player}   /   PID {self.s.client.renderer.pid}"),
            ]
            if action in ("apply", "test", "undo"):
                rows += [
                    (
                        "warn",
                        "Только в памяти."
                        if self.s.demo
                        else "Реальная запись madVR. Не закрывайте плеер. Вне devices настройки общие для всех дисплеев.",
                    )
                ]
            elif action == "quit" and self.s.undo:
                rows.append(
                    ("warn", "Применённые настройки останутся. После выхода быстрый откат недоступен.")
                )
            rows += [("", "")]
            if action == "undo":
                old = {c.path: c.after for c in self.s.undo}
                new = {c.path: c.before for c in self.s.undo}
            else:
                old, new = self.s.values, self.draft
            for p, v in new.items():
                rows.extend([("dim", p), ("accent", f"{printable(old.get(p))}  →  {printable(v)}")])
            return rows
        if self.mode == "log":
            return [("title", "Журнал сеанса"), ("dim", "Резервные копии: " + str(BACKUPS))] + [
                ("", x) for x in reversed(self.logs)
            ]
        return [
            ("title", "Навигация и редактирование"),
            ("dim", "DEMO: учебные данные. LIVE: реальный плеер. RO: только чтение."),
            ("dim", "Команды вводятся в английской раскладке. Только Y подтверждает действие."),
            ("", "↑ ↓ / PgUp PgDn / Home End     Выбор"),
            ("", "Enter / →    Открыть раздел или поле; ← / Esc    Назад"),
            ("", "G    Корень    H    HDR активного дисплея    Tab    Листать карточку"),
            ("", "/    Поиск по ID, пути и описанию. Enter переходит к найденному полю."),
            ("", "В редакторе: число с клавиатуры, ← → для списка, Enter в черновик, Esc отмена."),
            ("", "D    Черновик    Del    Убрать правку    X    Очистить всё"),
            ("", "T    Проба на 10 с    Esc во время пробы    Вернуть сейчас"),
            ("", "A    Применить все правки    U    Откатить последнее применение"),
            ("", "E    Экспорт поля в JSON (в текущую папку; возможны личные данные)"),
            ("", "F5    Перечитать снимок    L    Журнал    Q    Выход"),
            ("warn", "Данные не обновляются сами. Перед записью снимок проверяется ещё раз."),
            ("dim", "Не закрывайте плеер во время записи. После принудительного выхода проверьте настройки."),
        ]

    def paint(self):
        size = self.app.output.get_size()
        w, h = size.columns - 1, size.rows
        if w < 68 or h < 16:
            if self.busy:
                return [("class:warn", "Операция не завершена. Не закрывайте окно. Esc: прервать пробу.")]
            if self.confirm == "quit":
                return [("class:warn", "Выйти без отката? Черновик будет потерян. Y / N")]
            return [("class:warn", "Увеличьте окно до 70 × 16. Q: выход")]
        s, lines = self.s, []

        def line(*spans):
            lines.append([("class:" + style if style else "", str(value)) for style, value in spans])

        def full(style, text):
            line((style, fit(text, w)))

        def wrap(parts, width):
            return [
                (style, part)
                for style, text in parts
                for part in (
                    textwrap.wrap(printable(text), width=width, break_on_hyphens=False) if text else [""]
                )
            ]

        badge = " DEMO " if s.demo else " LIVE "
        if s.readonly:
            badge += "RO "
        top = (
            f"  madVR  /  {s.player}  /  {s.monitor}  /  r{s.snapshot.revision}   PID {s.client.renderer.pid}"
        )
        line(("demo" if s.demo else "live", badge), ("top", fit(top, w - len(badge))))
        count = f"  правок: {len(self.draft)}  "
        location = {
            "search": "Поиск: " + self.query + "▏",
            "draft": "Черновик",
            "log": "Журнал",
            "help": "Справка",
        }.get(self.mode, self.cwd)
        line(("crumb", fit("  " + location, w - len(count))), ("demo" if self.draft else "crumb", count))
        content = h - 5
        commands = " ↑↓ выбор  Enter открыть  ← назад  / поиск  H HDR  F1 помощь  Q выход"
        status = self.message
        if self.busy:
            remaining = max(0, math.ceil(self.deadline - time.monotonic()))
            text = (
                f"Проба: возврат через {remaining} с. Esc: вернуть сейчас."
                if remaining
                else "AutoNet: выполняется проверка..."
            )
            full("accent", "  " + text)
            commands, status = "  Не закрывайте плеер до завершения.", ""
        elif self.confirm or self.mode in ("help", "log"):
            rows = wrap(self.modal(), w - 4)
            self.scroll = min(self.scroll, max(0, len(rows) - content))
            for style, text in rows[self.scroll : self.scroll + content]:
                full(style, "  " + text)
            commands = (
                "  Y подтвердить   Esc отменить   ↑↓ листать"
                if self.confirm
                else "  ↑↓ листать   Esc закрыть"
            )
            status = ""
        else:
            left = int(w * 0.52)
            right = w - left - 3
            idx = f"{self.pos + 1 if self.items else 0}/{len(self.items)}"
            line(("dim", fit("  ПАРАМЕТРЫ   " + idx, left)), ("rule", " │ "), ("dim", "ЗНАЧЕНИЕ И СВОЙСТВА"))
            rows = content - 1
            self.offset = max(0, min(self.offset, self.pos))
            self.offset = max(self.offset, self.pos - rows + 1)
            card = wrap(self.card(self.selected), right)
            if self.scroll >= len(card):
                self.scroll = 0
            for i in range(rows):
                j = self.offset + i
                text, style = "", ""
                if j < len(self.items):
                    path = self.items[j]
                    row = s.nodes[path]
                    key = row["id"]
                    if path in s.children:
                        value = GROUPS.get(key, row["name"])
                        if path == s.target:
                            value = "* " + value
                        text, style = "  > " + key + ("   " + value if value != key else ""), "folder"
                    else:
                        props = row["props"]
                        value = self.draft.get(path, props.get("value", ""))
                        if row["type"] == "binary":
                            value = f"{len(value) // 2} Б"
                        modified = path in self.draft
                        style = "warn" if modified else ("dim" if path in s.locked else "")
                        lead = "  * " if modified else "    "
                        if self.mode in ("search", "draft") and path.startswith("/root/devices/"):
                            device = "/".join(path.split("/")[:4])
                            key = key + " / " + s.nodes[device]["name"]
                        label_width = max(15, int(left * 0.64))
                        text = lead + fit(key, label_width) + "  " + printable(value)
                    if j == self.pos:
                        text, style = "›" + text[1:], "choice"
                k = self.scroll + i
                desc_style, desc = card[k] if k < len(card) else ("", "")
                line(
                    (style, fit(text, left)),
                    ("rule", " │ "),
                    (desc_style, short(desc, right) if desc else ""),
                )
            if self.mode == "edit":
                commands = "  ← → выбрать   Enter в черновик   Esc отменить"
            elif self.mode == "search":
                commands = "  Введите запрос   ↑↓ выбрать   Enter перейти   Esc назад"
            elif self.draft:
                commands = "  D список   T проба 10 с   A применить   Del убрать   X очистить"
            elif s.undo:
                commands = "  U откатить   / поиск   H HDR   G корень   F5 обновить   F1 помощь"
            if not status:
                status = f"Снимок: {len(s.snapshot.settings)} полей   F5 обновить   E JSON   L журнал   Tab свойства"
        while len(lines) < h - 3:
            full("", " ")
        full("rule", "─" * w)
        full("error" if self.error else "accent", "  " + status)
        full("bottom", commands)
        result = []
        for i, spans in enumerate(lines):
            if i:
                result.append(("", "\n"))
            result.extend(spans)
        return result


def inspect_settings(client, query):
    """Non-interactive, read-only diagnostics. Avoid raw IDs, free text and binary content."""
    snapshot = client.read()
    info = client.renderer
    result = {
        "mode": "demo" if info.simulated else "live",
        "read_only": True,
        "player": info.player,
        "monitor": info.monitor,
        "version": info.version,
        "revision": snapshot.revision,
        "field_count": len(snapshot.settings),
        "target_issue": snapshot.target_issue,
        "target": snapshot.target.name if snapshot.target else None,
    }
    if query:
        labels = descriptions()
        matches = []
        for item in snapshot.find(query):
            display = next((d for d in snapshot.displays if item.path.startswith(d.path + "/")), None)
            row = {
                "id": item.id,
                "kind": item.kind,
                "description": labels.get(item.id),
                "display": display.name if display else None,
                "is_target": display == snapshot.target if display else None,
                "read_only_reason": item.read_only_reason,
            }
            if item.kind in ("integer", "boolean") or item.choices:
                row.update(value=item.value, default=item.default, bounds=item.bounds, choices=item.choices)
            else:
                row["omitted"] = "binary or free text"
            matches.append(row)
        result["matches"] = matches
    print(json.dumps(result, indent=2, ensure_ascii=False))


def main():
    multiprocessing.freeze_support()
    if not sys.stdout.isatty() and hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--demo", action="store_true", help="учебные настройки без плеера")
    mode.add_argument("--folder", type=Path, help="каталог установленного madVR")
    parser.add_argument("--read-only", action="store_true", help="полностью запретить изменения")
    parser.add_argument(
        "--inspect", nargs="?", const="", metavar="ID", help="только чтение: показать JSON и выйти"
    )
    args = parser.parse_args()
    interactive = args.inspect is None
    if interactive:
        try:
            import prompt_toolkit  # noqa: F401
        except ImportError:
            parser.exit(
                1, "Для интерфейса установите prompt_toolkit: python -m pip install prompt_toolkit==3.0.52\n"
            )
        if not sys.stdin.isatty() or not sys.stdout.isatty():
            parser.exit(1, "Откройте Windows Terminal или добавьте --inspect для вывода JSON.\n")
    try:
        if interactive and not args.demo:
            print("AutoNet: подключение к локальному madVR...", flush=True)
        write = interactive and not args.read_only
        with net.demo(write=write) if args.demo else net.connect(folder=args.folder, write=write) as client:
            if interactive:
                Browser(BrowserSession(client)).app.run()
            else:
                inspect_settings(client, args.inspect)
    except (net.MadVRError, OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\nПроверьте видео с madVR Build 210 x64 и путь --folder. Без плеера: --demo.\n")
    except (EOFError, KeyboardInterrupt):
        pass


if __name__ == "__main__":
    main()

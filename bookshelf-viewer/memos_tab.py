import os
import re
from datetime import datetime

from nicegui import ui

import notes

TAG_COLORS = {
    "labnote": "#a8d5b5",
}
DEFAULT_TAG_COLOR = "#e0e0e0"

DATE_PREFIX_RE = re.compile(r"^\d{6}_")


def _display_title(stem: str) -> str:
    return DATE_PREFIX_RE.sub("", stem)


def load_memos() -> list[dict]:
    memos = []
    for record in notes.load_folder("研究/memo"):
        meta = record.meta
        memos.append(
            {
                "title": _display_title(record.stem),
                "tags": meta.get("tags") or [],
                "date": meta.get("date"),
                "date_parsed": notes.parse_flexible_date(meta.get("date")),
                "mtime": os.path.getmtime(record.path),
                "obsidian_url": record.obsidian_url,
            }
        )
    return memos


def _sort_key(memo: dict):
    if memo["date_parsed"] != datetime.min:
        return (1, memo["date_parsed"])
    return (0, memo["mtime"])


def memo_card(memo: dict):
    with ui.card().classes("w-full max-w-xl"):
        ui.link(memo["title"], target=memo["obsidian_url"]).classes("text-base font-semibold no-underline")
        date_label = str(memo["date"]) if memo["date"] else "日付不明"
        ui.label(date_label).classes("text-xs text-gray-500")
        if memo["tags"]:
            with ui.row().classes("gap-1 mt-1"):
                for tag in memo["tags"]:
                    color = TAG_COLORS.get(tag, DEFAULT_TAG_COLOR)
                    ui.badge(tag).style(f"background-color: {color}; color: #333;")


def build_panel(memos: list[dict]):
    with ui.row().classes("ml-4 mt-2 gap-4 items-center"):
        search = ui.input(placeholder="タイトルで検索").classes("w-64")
        mode = ui.select(["すべて", "実験ノート(labnote)"], value="すべて", label="表示").classes("w-48")

    container = ui.column().classes("w-full ml-4 mt-4 gap-2")

    def render():
        container.clear()
        query = (search.value or "").strip().lower()
        group = memos
        if query:
            group = [m for m in group if query in m["title"].lower()]
        if mode.value == "実験ノート(labnote)":
            group = [m for m in group if "labnote" in m["tags"]]

        group = sorted(group, key=_sort_key, reverse=True)

        with container:
            ui.label(f"{len(group)}件").classes("text-sm text-gray-500")
            for m in group:
                memo_card(m)

    search.on_value_change(render)
    mode.on_value_change(render)
    render()

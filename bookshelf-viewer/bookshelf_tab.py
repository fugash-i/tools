from nicegui import ui

import notes

STATUS_ORDER = ["読書中", "積読", "読了"]

CATEGORY_COLORS = {
    "小説": "#a8d5b5",
    "新書・実用書": "#f0d9a0",
    "エッセイ": "#c5b0d5",
    "漫画": "#f0b0c0",
    "ノンフィクション": "#b0d0f0",
}
DEFAULT_CATEGORY_COLOR = "#e0e0e0"


def load_books() -> list[dict]:
    books = []
    for record in notes.load_folder("bookshelf", exclude_names=frozenset({"bookshelf.md"})):
        meta = record.meta
        books.append(
            {
                "title": meta.get("title") or record.stem,
                "status": meta.get("status", ""),
                "category": meta.get("Category", ""),
                "author": meta.get("Author", "") or "",
                "publisher": meta.get("Publisher", ""),
                "date": meta.get("Date", ""),
                "isbn": meta.get("ISBN", ""),
                "cover": meta.get("書影", ""),
                "created": notes.parse_flexible_date(meta.get("作成日時")),
                "obsidian_url": record.obsidian_url,
            }
        )
    return books


def book_card(book: dict):
    color = CATEGORY_COLORS.get(book["category"], DEFAULT_CATEGORY_COLOR)
    with ui.column().classes("items-center w-28 gap-0"):
        with ui.link(target=book["obsidian_url"]).classes("no-underline"):
            if book["cover"]:
                ui.image(book["cover"]).classes("w-24 h-36 object-cover rounded shadow")
            else:
                with ui.element("div").classes("w-24 h-36 bg-gray-200 rounded flex items-center justify-center"):
                    ui.icon("menu_book", size="2rem").classes("text-gray-400")
            ui.label(book["title"]).classes("text-xs text-center mt-1 leading-tight").style(
                "max-width: 6rem; color: inherit;"
            )
        ui.badge(book["category"] or "未分類").style(f"background-color: {color}; color: #333;").classes("mt-1")


def build_panel(books: list[dict]):
    with ui.row().classes("ml-4 mt-2 gap-4 items-center"):
        search = ui.input(placeholder="タイトル・著者で検索").classes("w-64")
        categories = sorted({b["category"] for b in books if b["category"]})
        category_filter = ui.select(
            ["すべて"] + categories, value="すべて", label="カテゴリ"
        ).classes("w-48")

    section_containers = ui.column().classes("w-full")

    def render():
        section_containers.clear()
        query = (search.value or "").strip().lower()
        cat = category_filter.value

        with section_containers:
            for status in STATUS_ORDER:
                group = [b for b in books if b["status"] == status]
                if query:
                    group = [
                        b
                        for b in group
                        if query in b["title"].lower() or query in b["author"].lower()
                    ]
                if cat and cat != "すべて":
                    group = [b for b in group if b["category"] == cat]
                if not group:
                    continue
                group.sort(key=lambda b: b["created"], reverse=True)

                ui.label(f"{status} ({len(group)})").classes("text-lg font-semibold mt-6 ml-4")
                with ui.row().classes("flex-wrap gap-4 ml-4 mt-2"):
                    for b in group:
                        book_card(b)

    search.on_value_change(render)
    category_filter.on_value_change(render)
    render()

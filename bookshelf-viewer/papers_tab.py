from nicegui import ui

import notes

READ_LABELS = {"Yes": "既読", "No": "未読", None: "不明"}
READ_COLORS = {"Yes": "#a8d5b5", "No": "#e0e0e0", None: "#f0d9a0"}


def _category(tags: list) -> str:
    if "journal-archived" in tags:
        return "生物学系"
    if "reports" in tags:
        return "言語学系"
    return "未分類"


def load_papers() -> list[dict]:
    papers = []
    for record in notes.load_folder("paper"):
        meta = record.meta
        tags = meta.get("tags") or []
        read = meta.get("read")
        if read not in ("Yes", "No"):
            read = None
        papers.append(
            {
                "title": meta.get("title") or record.stem,
                "authors": meta.get("First Author") or meta.get("Authors") or "",
                "journal": meta.get("Journal") or "",
                "pub_date": notes.parse_flexible_date(meta.get("Publication Date")),
                "read": read,
                "category": _category(tags),
                "url": meta.get("URL", ""),
                "pdf_url": meta.get("pdf_url", ""),
                "obsidian_url": record.obsidian_url,
            }
        )
    return papers


def paper_card(paper: dict):
    with ui.card().classes("w-full max-w-2xl"):
        with ui.row().classes("items-center justify-between w-full no-wrap"):
            with ui.column().classes("gap-0"):
                ui.link(paper["title"], target=paper["obsidian_url"]).classes(
                    "text-base font-semibold no-underline"
                )
                subtitle = " · ".join(
                    s for s in [paper["journal"], paper["authors"]] if s
                )
                if subtitle:
                    ui.label(subtitle).classes("text-xs text-gray-500")
            with ui.row().classes("items-center gap-2 no-wrap"):
                if paper["url"]:
                    with ui.link(target=paper["url"]).props("new-tab"):
                        ui.icon("link")
                if paper["pdf_url"]:
                    with ui.link(target=paper["pdf_url"]).props("new-tab"):
                        ui.icon("picture_as_pdf")
                color = READ_COLORS[paper["read"]]
                ui.badge(READ_LABELS[paper["read"]]).style(f"background-color: {color}; color: #333;")


def build_panel(papers: list[dict]):
    with ui.row().classes("ml-4 mt-2 gap-4 items-center"):
        search = ui.input(placeholder="タイトル・著者・journalで検索").classes("w-64")
        read_filter = ui.select(
            ["すべて", "未読", "既読", "不明"], value="すべて", label="既読状態"
        ).classes("w-32")
        category_filter = ui.select(
            ["すべて", "生物学系", "言語学系", "未分類"], value="すべて", label="カテゴリ"
        ).classes("w-32")

    container = ui.column().classes("w-full ml-4 mt-4 gap-2")

    read_query_map = {"未読": "No", "既読": "Yes", "不明": None}

    def render():
        container.clear()
        query = (search.value or "").strip().lower()
        group = papers
        if query:
            group = [
                p
                for p in group
                if query in p["title"].lower()
                or query in p["authors"].lower()
                or query in p["journal"].lower()
            ]
        if read_filter.value != "すべて":
            group = [p for p in group if p["read"] == read_query_map[read_filter.value]]
        if category_filter.value != "すべて":
            group = [p for p in group if p["category"] == category_filter.value]

        group = sorted(group, key=lambda p: p["pub_date"], reverse=True)

        with container:
            ui.label(f"{len(group)}件").classes("text-sm text-gray-500")
            for p in group:
                paper_card(p)

    search.on_value_change(render)
    read_filter.on_value_change(render)
    category_filter.on_value_change(render)
    render()

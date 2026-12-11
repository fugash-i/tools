from nicegui import app, ui

import bookshelf_tab
import memos_tab
import papers_tab

books = bookshelf_tab.load_books()
papers = papers_tab.load_papers()
memos = memos_tab.load_memos()

dark_mode = ui.dark_mode(app.storage.general.get("dark_mode", False))


def apply_body_theme(is_dark: bool) -> None:
    if is_dark:
        ui.query("body").classes(add="bg-gray-900 text-white", remove="bg-white text-black")
    else:
        ui.query("body").classes(add="bg-white text-black", remove="bg-gray-900 text-white")


apply_body_theme(dark_mode.value)


def on_theme_toggle(e) -> None:
    app.storage.general["dark_mode"] = e.value
    apply_body_theme(e.value)


with ui.row().classes("w-full items-center justify-between mt-4 pr-4"):
    ui.label("🗂 Vault Dashboard").classes("text-2xl font-bold ml-4")
    with ui.row().classes("items-center gap-1"):
        ui.icon("light_mode", size="1.2rem")
        ui.switch(value=dark_mode.value).bind_value(dark_mode, "value").on_value_change(on_theme_toggle)
        ui.icon("dark_mode", size="1.2rem")

with ui.tabs() as tabs:
    ui.tab("bookshelf", label="📚 Bookshelf")
    ui.tab("papers", label="📄 Papers")
    ui.tab("memos", label="🧪 Research Memos")

with ui.tab_panels(tabs, value="bookshelf", keep_alive=False).classes("w-full"):
    with ui.tab_panel("bookshelf"):
        bookshelf_tab.build_panel(books)
    with ui.tab_panel("papers"):
        papers_tab.build_panel(papers)
    with ui.tab_panel("memos"):
        memos_tab.build_panel(memos)

ui.run(title="Vault Dashboard", port=8901, reload=False)

from __future__ import annotations

from textual.app import ComposeResult
from textual.widget import Widget
from textual.widgets import DataTable


class ConfigList(Widget):
    DEFAULT_CSS = """
    ConfigList { height: 1fr; }
    ConfigList DataTable { height: 1fr; }
    """

    def compose(self) -> ComposeResult:
        yield DataTable(cursor_type="row", zebra_stripes=True)

    def on_mount(self) -> None:
        t = self.query_one(DataTable)
        t.add_columns(" # ", "Key", "Value", "Type")
        t.focus()

    def load(self, configs: list[dict]) -> None:
        t = self.query_one(DataTable)
        saved = t.cursor_row
        t.clear()
        for i, config in enumerate(configs, 1):
            t.add_row(
                str(i),
                config["key"],
                config["value"],
                config["value_type"],
                key=config["id"],
            )
        if configs and saved >= 0:
            t.move_cursor(row=min(saved, len(configs) - 1))

    @property
    def cursor_row(self) -> int:
        return self.query_one(DataTable).cursor_row
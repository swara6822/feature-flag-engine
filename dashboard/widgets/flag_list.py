from __future__ import annotations

from textual.app import ComposeResult
from textual.widget import Widget
from textual.widgets import DataTable


class FlagList(Widget):
    DEFAULT_CSS = """
    FlagList { height: 1fr; }
    FlagList DataTable { height: 1fr; }
    """

    def compose(self) -> ComposeResult:
        yield DataTable(cursor_type="row", zebra_stripes=True)

    def on_mount(self) -> None:
        t = self.query_one(DataTable)
        t.add_columns(" # ", "Key", "Status", "Rollout", "Segments", "Description")
        t.focus()

    def load(self, flags: list[dict]) -> None:
        t = self.query_one(DataTable)
        saved = t.cursor_row          # preserve cursor position across refreshes
        t.clear()
        for i, flag in enumerate(flags, 1):
            status   = "✅  ON " if flag["enabled"] else "❌  OFF"
            segments = ", ".join(flag["target_segments"]) or "Everyone"
            t.add_row(
                str(i),
                flag["key"],
                status,
                f"{flag['rollout_percentage']}%",
                segments,
                flag.get("description", ""),
                key=flag["id"],
            )
        if flags and saved >= 0:
            t.move_cursor(row=min(saved, len(flags) - 1))

    @property
    def cursor_row(self) -> int:
        return self.query_one(DataTable).cursor_row
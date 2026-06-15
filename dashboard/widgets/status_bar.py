from __future__ import annotations

from textual.app import ComposeResult
from textual.widget import Widget
from textual.widgets import Static


class WSStatusBar(Widget):
    DEFAULT_CSS = """
    WSStatusBar {
        height: 1;
        padding: 0 1;
        background: $surface;
        border-top: solid $primary;
    }
    """

    def compose(self) -> ComposeResult:
        yield Static("● Connecting to backend...", id="ws-label")

    def set_connected(self, connections: int) -> None:
        self.query_one("#ws-label", Static).update(
            f"[bold green]●[/bold green] Connected — "
            f"{connections} client(s) — real-time push active"
        )

    def set_disconnected(self, retry_in: int = 3) -> None:
        self.query_one("#ws-label", Static).update(
            f"[bold red]●[/bold red] Disconnected from backend — "
            f"retrying in {retry_in}s..."
        )
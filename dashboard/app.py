"""
dashboard/app.py — Feature Flag & Config Manager TUI

Run from the project root (with backend venv active):
    cd dashboard && python app.py

Controls:
    ↑ ↓       Navigate rows
    Space     Toggle selected feature flag
    Tab       Switch between Flags / Configs tab
    R         Force refresh from API
    Q         Quit
"""

from __future__ import annotations

import asyncio
import json
import os
import sys

# Make sure sibling packages (widgets/, screens/) are importable
sys.path.insert(0, os.path.dirname(__file__))

import httpx
import websockets
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.widgets import Footer, Header, TabbedContent, TabPane
from textual import work

from widgets.flag_list import FlagList
from widgets.config_list import ConfigList
from widgets.status_bar import WSStatusBar

BASE_URL = os.getenv("FEATURE_FLAG_API_URL", "http://localhost:8000/api/v1")
WS_URL   = os.getenv("FEATURE_FLAG_WS_URL",  "ws://localhost:8000/ws")


class FeatureFlagManagerApp(App):
    TITLE     = "🚀 Feature Flag & Config Manager"
    SUB_TITLE = f"→ {BASE_URL}"

    CSS = """
    TabbedContent, TabPane {
        height: 1fr;
        padding: 0;
    }
    """

    BINDINGS = [
        Binding("q",     "quit",         "Quit"),
        Binding("space", "toggle_flag",  "Toggle Flag"),
        Binding("r",     "refresh_all",  "Refresh"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self._flag_ids:   list[str] = []
        self._config_ids: list[str] = []

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with TabbedContent(initial="tab-flags"):
            with TabPane("🚩 Feature Flags  [Space=Toggle]", id="tab-flags"):
                yield FlagList(id="flag-list")
            with TabPane("⚙️  Remote Configs", id="tab-configs"):
                yield ConfigList(id="config-list")
        yield WSStatusBar(id="ws-bar")
        yield Footer()

    async def on_mount(self) -> None:
        await self.action_refresh_all()
        self._ws_listener()           # starts background worker

    # ------------------------------------------------------------------
    # HTTP helpers
    # ------------------------------------------------------------------

    async def _get_flags(self) -> list[dict]:
        async with httpx.AsyncClient(timeout=5.0) as c:
            r = await c.get(f"{BASE_URL}/flags/")
            r.raise_for_status()
            return r.json()

    async def _get_configs(self) -> list[dict]:
        async with httpx.AsyncClient(timeout=5.0) as c:
            r = await c.get(f"{BASE_URL}/configs/")
            r.raise_for_status()
            return r.json()

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    async def action_refresh_all(self) -> None:
        try:
            flags = await self._get_flags()
            self._flag_ids = [f["id"] for f in flags]
            self.query_one(FlagList).load(flags)
        except Exception as exc:
            self.notify(f"Flags load error: {exc}", severity="error")

        try:
            configs = await self._get_configs()
            self._config_ids = [c["id"] for c in configs]
            self.query_one(ConfigList).load(configs)
        except Exception as exc:
            self.notify(f"Configs load error: {exc}", severity="error")

    async def action_toggle_flag(self) -> None:
        """Toggle the currently selected feature flag (Space)."""
        flag_list = self.query_one(FlagList)
        row = flag_list.cursor_row

        if row < 0 or row >= len(self._flag_ids):
            self.notify("Select a flag first  (↑↓ to navigate)", severity="warning")
            return

        flag_id = self._flag_ids[row]
        try:
            async with httpx.AsyncClient(timeout=5.0) as c:
                r = await c.post(f"{BASE_URL}/flags/{flag_id}/toggle")
                r.raise_for_status()
                flag = r.json()
            state = "ON  ✅" if flag["enabled"] else "OFF ❌"
            self.notify(f"'{flag['key']}' → {state}", timeout=3)
            # The WebSocket broadcast triggers an automatic table refresh
        except Exception as exc:
            self.notify(f"Toggle failed: {exc}", severity="error")

    # ------------------------------------------------------------------
    # WebSocket background listener — runs forever, reconnects on drop
    # ------------------------------------------------------------------

    @work(exclusive=True)
    async def _ws_listener(self) -> None:
        ws_bar = self.query_one(WSStatusBar)
        while True:
            try:
                async with websockets.connect(WS_URL) as ws:
                    async for raw in ws:
                        msg    = json.loads(raw)
                        event  = msg.get("event", "")
                        entity = msg.get("entity_type", "")

                        if event == "CONNECTED":
                            conns = msg.get("data", {}).get("connections", 1)
                            ws_bar.set_connected(conns)
                            continue

                        # Refresh the correct table when a mutation is broadcast
                        if entity == "feature_flag":
                            flags = await self._get_flags()
                            self._flag_ids = [f["id"] for f in flags]
                            self.query_one(FlagList).load(flags)
                        elif entity == "remote_config":
                            configs = await self._get_configs()
                            self._config_ids = [c["id"] for c in configs]
                            self.query_one(ConfigList).load(configs)

                        self.notify(
                            f"[{event}] {entity.replace('_', ' ')}",
                            timeout=2,
                        )

            except Exception:
                ws_bar.set_disconnected(retry_in=3)
                await asyncio.sleep(3)


if __name__ == "__main__":
    FeatureFlagManagerApp().run()
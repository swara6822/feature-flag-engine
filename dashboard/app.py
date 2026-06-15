"""
dashboard/app.py — Feature Flag & Config Manager TUI

Controls:
    ↑ ↓       Navigate rows
    Space     Toggle selected feature flag
    C         Create new flag or config (based on active tab)
    D         Delete selected flag or config
    E     Edit rule (rollout %, segments) or config value
    Tab       Switch between Flags / Configs tab
    R         Force refresh from API
    Q         Quit
"""

from __future__ import annotations

import asyncio
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

import httpx
import websockets
from textual import work
from textual.app import App, ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import (
    Button,
    Footer,
    Header,
    Input,
    Label,
    Static,
    TabbedContent,
    TabPane,
)

from widgets.flag_list import FlagList
from widgets.config_list import ConfigList
from widgets.status_bar import WSStatusBar

BASE_URL = os.getenv("FEATURE_FLAG_API_URL", "http://localhost:8000/api/v1")
WS_URL   = os.getenv("FEATURE_FLAG_WS_URL",  "ws://localhost:8000/ws")


# ---------------------------------------------------------------------------
# Modal — Create Flag
# ---------------------------------------------------------------------------

class CreateFlagModal(ModalScreen):
    CSS = """
    CreateFlagModal { align: center middle; }
    #dialog {
        background: $surface;
        border: thick $success;
        padding: 1 2;
        width: 58;
        height: auto;
    }
    #title { text-style: bold; margin-bottom: 1; }
    Input  { margin-bottom: 1; }
    #hint  { color: $text-muted; margin-bottom: 1; }
    #btns  { height: 3; align: center middle; margin-top: 1; }
    Button { margin: 0 1; }
    """

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label("➕  Create Feature Flag", id="title")
            yield Input(placeholder="Key  e.g. dark_mode", id="key")
            yield Input(placeholder="Description (optional)", id="desc")
            yield Input(placeholder="Rollout %  (0-100, default 100)", id="rollout")
            yield Label("Target segments — comma-separated, leave blank for Everyone", id="hint")
            yield Input(placeholder="e.g. beta_users, internal_qa", id="segments")
            with Horizontal(id="btns"):
                yield Button("Create", variant="success", id="ok")
                yield Button("Cancel", id="cancel")

    def on_mount(self) -> None:
        self.query_one("#key", Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss(None)
            return

        key = self.query_one("#key", Input).value.strip()
        if not key:
            self.notify("Key is required", severity="warning")
            return

        rollout_raw = self.query_one("#rollout", Input).value.strip()
        try:
            rollout = max(0, min(100, int(rollout_raw))) if rollout_raw else 100
        except ValueError:
            rollout = 100

        segments_raw = self.query_one("#segments", Input).value.strip()
        segments = [s.strip() for s in segments_raw.split(",") if s.strip()]

        self.dismiss({
            "key": key,
            "description": self.query_one("#desc", Input).value.strip(),
            "enabled": False,
            "rollout_percentage": rollout,
            "target_segments": segments,
        })


# ---------------------------------------------------------------------------
# Modal — Edit Flag Rule
# ---------------------------------------------------------------------------

class EditFlagModal(ModalScreen):
    CSS = """
    EditFlagModal { align: center middle; }
    #dialog {
        background: $surface;
        border: thick $primary;
        padding: 1 2;
        width: 58;
        height: auto;
    }
    #title { text-style: bold; margin-bottom: 1; }
    Input  { margin-bottom: 1; }
    #btns  { height: 3; align: center middle; margin-top: 1; }
    Button { margin: 0 1; }
    """

    def __init__(self, flag: dict) -> None:
        super().__init__()
        self._flag = flag

    def compose(self) -> ComposeResult:
        f = self._flag
        segments = ", ".join(f.get("target_segments", []))
        with Vertical(id="dialog"):
            yield Label(f"✏️   Edit Rule: {f['key']}", id="title")
            yield Input(value=f.get("description", ""), placeholder="Description", id="desc")
            yield Input(
                value=str(f.get("rollout_percentage", 100)),
                placeholder="Rollout % (0-100)",
                id="rollout",
            )
            yield Input(
                value=segments,
                placeholder="Target segments (comma-separated, blank = Everyone)",
                id="segments",
            )
            with Horizontal(id="btns"):
                yield Button("Save", variant="primary", id="ok")
                yield Button("Cancel", id="cancel")

    def on_mount(self) -> None:
        self.query_one("#rollout", Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss(None)
            return

        rollout_raw = self.query_one("#rollout", Input).value.strip()
        try:
            rollout = max(0, min(100, int(rollout_raw))) if rollout_raw else 100
        except ValueError:
            rollout = 100

        segments_raw = self.query_one("#segments", Input).value.strip()
        segments = [s.strip() for s in segments_raw.split(",") if s.strip()]

        self.dismiss({
            "description": self.query_one("#desc", Input).value.strip(),
            "rollout_percentage": rollout,
            "target_segments": segments,
        })


# ---------------------------------------------------------------------------
# Modal — Create Config
# ---------------------------------------------------------------------------

class CreateConfigModal(ModalScreen):
    CSS = """
    CreateConfigModal { align: center middle; }
    #dialog {
        background: $surface;
        border: thick $success;
        padding: 1 2;
        width: 58;
        height: auto;
    }
    #title { text-style: bold; margin-bottom: 1; }
    Input  { margin-bottom: 1; }
    #hint  { color: $text-muted; margin-bottom: 1; }
    #btns  { height: 3; align: center middle; margin-top: 1; }
    Button { margin: 0 1; }
    """

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label("➕  Create Remote Config", id="title")
            yield Input(placeholder="Key  e.g. welcome_message", id="key")
            yield Input(placeholder="Value", id="value")
            yield Label("Type: string | integer | float | boolean | json", id="hint")
            yield Input(value="string", placeholder="Value type", id="vtype")
            with Horizontal(id="btns"):
                yield Button("Create", variant="success", id="ok")
                yield Button("Cancel", id="cancel")

    def on_mount(self) -> None:
        self.query_one("#key", Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss(None)
            return

        key = self.query_one("#key", Input).value.strip()
        if not key:
            self.notify("Key is required", severity="warning")
            return

        self.dismiss({
            "key": key,
            "value": self.query_one("#value", Input).value.strip(),
            "value_type": self.query_one("#vtype", Input).value.strip() or "string",
        })


# ---------------------------------------------------------------------------
# Modal — Edit Config
# ---------------------------------------------------------------------------

class EditConfigModal(ModalScreen):
    CSS = """
    EditConfigModal { align: center middle; }
    #dialog {
        background: $surface;
        border: thick $primary;
        padding: 2 4;
        width: 58;
        height: auto;
    }
    #title { text-style: bold; margin-bottom: 1; }
    Input  { margin-bottom: 1; }
    #hint  { color: $text-muted; margin-bottom: 1; }
    #btns  { height: 3; align: center middle; margin-top: 1; }
    Button { margin: 0 1; }
    """

    def __init__(self, config: dict) -> None:
        super().__init__()
        self._config = config

    def compose(self) -> ComposeResult:
        c = self._config
        with Vertical(id="dialog"):
            yield Label(f"✏️   Edit Config: {c['key']}", id="title")
            yield Input(value=c.get("value", ""), placeholder="Value", id="value")
            yield Label("Type: string | integer | float | boolean | json", id="hint")
            yield Input(value=c.get("value_type", "string"), placeholder="Value type", id="vtype")
            with Horizontal(id="btns"):
                yield Button("Save", variant="primary", id="ok")
                yield Button("Cancel", id="cancel")

    def on_mount(self) -> None:
        self.query_one("#value", Input).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "cancel":
            self.dismiss(None)
            return
        self.dismiss({
            "value": self.query_one("#value", Input).value.strip(),
            "value_type": self.query_one("#vtype", Input).value.strip() or "string",
        })


# ---------------------------------------------------------------------------
# Modal — Confirm Delete
# ---------------------------------------------------------------------------

class ConfirmModal(ModalScreen):
    CSS = """
    ConfirmModal { align: center middle; }
    #dialog {
        background: $surface;
        border: thick $error;
        padding: 1 2;
        width: 48;
        height: auto;
    }
    #msg  { margin-bottom: 1; }
    #btns { height: 3; align: center middle; margin-top: 1; }
    Button { margin: 0 1; }
    """

    def __init__(self, message: str) -> None:
        super().__init__()
        self._message = message

    def compose(self) -> ComposeResult:
        with Vertical(id="dialog"):
            yield Label(self._message, id="msg")
            with Horizontal(id="btns"):
                yield Button("Yes, Delete", variant="error", id="yes")
                yield Button("Cancel", id="cancel")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(event.button.id == "yes")


# ---------------------------------------------------------------------------
# Main App
# ---------------------------------------------------------------------------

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
        Binding("q",     "quit",        "Quit"),
        Binding("space", "toggle_flag", "Toggle"),
        Binding("c",     "create",      "Create"),
        Binding("d",     "delete",      "Delete"),
        Binding("e", "edit_rule",   "Edit Rule"),
        Binding("r",     "refresh_all", "Refresh"),
    ]

    def __init__(self) -> None:
        super().__init__()
        self._flag_ids:    list[str]  = []
        self._flag_data:   list[dict] = []
        self._config_ids:  list[str]  = []
        self._config_data: list[dict] = []

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        with TabbedContent(initial="tab-flags"):
            with TabPane("🏁 Feature Flags", id="tab-flags"):
                yield FlagList(id="flag-list")
            with TabPane("⚙️  Remote Configs", id="tab-configs"):
                yield ConfigList(id="config-list")
        yield WSStatusBar(id="ws-bar")
        yield Footer()

    async def on_mount(self) -> None:
        await self.action_refresh_all()
        self._ws_listener()

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def _active_tab(self) -> str:
        return self.query_one(TabbedContent).active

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
    # Refresh
    # ------------------------------------------------------------------

    async def action_refresh_all(self) -> None:
        try:
            flags = await self._get_flags()
            self._flag_ids   = [f["id"] for f in flags]
            self._flag_data  = flags
            self.query_one(FlagList).load(flags)
        except Exception as exc:
            self.notify(f"Flags error: {exc}", severity="error")

        try:
            configs = await self._get_configs()
            self._config_ids   = [c["id"] for c in configs]
            self._config_data  = configs
            self.query_one(ConfigList).load(configs)
        except Exception as exc:
            self.notify(f"Configs error: {exc}", severity="error")

    # ------------------------------------------------------------------
    # Toggle  (Space)
    # ------------------------------------------------------------------

    async def action_toggle_flag(self) -> None:
        if self._active_tab() != "tab-flags":
            self.notify("Switch to Flags tab to toggle", severity="warning")
            return

        row = self.query_one(FlagList).cursor_row
        if row < 0 or row >= len(self._flag_ids):
            self.notify("Select a flag first  (↑↓)", severity="warning")
            return

        flag_id = self._flag_ids[row]
        try:
            async with httpx.AsyncClient(timeout=5.0) as c:
                r = await c.post(f"{BASE_URL}/flags/{flag_id}/toggle")
                r.raise_for_status()
                flag = r.json()
            state = "ON  ✅" if flag["enabled"] else "OFF ❌"
            self.notify(f"'{flag['key']}' → {state}", timeout=3)
        except Exception as exc:
            self.notify(f"Toggle failed: {exc}", severity="error")

    # ------------------------------------------------------------------
    # Create  (C) — uses push_screen with callback (Textual 8.x compatible)
    # ------------------------------------------------------------------

    def action_create(self) -> None:
        if self._active_tab() == "tab-flags":
            self.push_screen(CreateFlagModal(), self._on_flag_created)
        else:
            self.push_screen(CreateConfigModal(), self._on_config_created)

    async def _on_flag_created(self, result: dict | None) -> None:
        if not result:
            return
        try:
            async with httpx.AsyncClient(timeout=5.0) as c:
                r = await c.post(f"{BASE_URL}/flags/", json=result)
                r.raise_for_status()
            self.notify(f"Flag '{result['key']}' created ✅", timeout=3)
        except Exception as exc:
            self.notify(f"Create failed: {exc}", severity="error")

    async def _on_config_created(self, result: dict | None) -> None:
        if not result:
            return
        try:
            async with httpx.AsyncClient(timeout=5.0) as c:
                r = await c.post(f"{BASE_URL}/configs/", json=result)
                r.raise_for_status()
            self.notify(f"Config '{result['key']}' created ✅", timeout=3)
        except Exception as exc:
            self.notify(f"Create failed: {exc}", severity="error")

    # ------------------------------------------------------------------
    # Delete  (D)
    # ------------------------------------------------------------------

    def action_delete(self) -> None:
        if self._active_tab() == "tab-flags":
            row = self.query_one(FlagList).cursor_row
            if row < 0 or row >= len(self._flag_ids):
                self.notify("Select a flag first  (↑↓)", severity="warning")
                return
            flag = self._flag_data[row]
            self.push_screen(
                ConfirmModal(f"Delete flag '{flag['key']}'?\nThis cannot be undone."),
                lambda confirmed: self._on_flag_delete_confirmed(confirmed, flag),
            )
        else:
            row = self.query_one(ConfigList).cursor_row
            if row < 0 or row >= len(self._config_ids):
                self.notify("Select a config first  (↑↓)", severity="warning")
                return
            config = self._config_data[row]
            self.push_screen(
                ConfirmModal(f"Delete config '{config['key']}'?\nThis cannot be undone."),
                lambda confirmed: self._on_config_delete_confirmed(confirmed, config),
            )

    async def _on_flag_delete_confirmed(self, confirmed: bool, flag: dict) -> None:
        if not confirmed:
            return
        try:
            async with httpx.AsyncClient(timeout=5.0) as c:
                r = await c.delete(f"{BASE_URL}/flags/{flag['id']}")
                r.raise_for_status()
            self.notify(f"Flag '{flag['key']}' deleted 🗑️", timeout=3)
        except Exception as exc:
            self.notify(f"Delete failed: {exc}", severity="error")

    async def _on_config_delete_confirmed(self, confirmed: bool, config: dict) -> None:
        if not confirmed:
            return
        try:
            async with httpx.AsyncClient(timeout=5.0) as c:
                r = await c.delete(f"{BASE_URL}/configs/{config['id']}")
                r.raise_for_status()
            self.notify(f"Config '{config['key']}' deleted 🗑️", timeout=3)
        except Exception as exc:
            self.notify(f"Delete failed: {exc}", severity="error")

    # ------------------------------------------------------------------
    # Edit Rule  (Enter)
    # ------------------------------------------------------------------

    def action_edit_rule(self) -> None:
        if self._active_tab() == "tab-flags":
            row = self.query_one(FlagList).cursor_row
            if row < 0 or row >= len(self._flag_ids):
                self.notify("Select a flag first  (↑↓)", severity="warning")
                return
            flag = self._flag_data[row]
            self.push_screen(
                EditFlagModal(flag),
                lambda result: self._on_flag_edited(result, flag),
            )
        else:
            row = self.query_one(ConfigList).cursor_row
            if row < 0 or row >= len(self._config_ids):
                self.notify("Select a config first  (↑↓)", severity="warning")
                return
            config = self._config_data[row]
            self.push_screen(
                EditConfigModal(config),
                lambda result: self._on_config_edited(result, config),
            )

    async def _on_flag_edited(self, result: dict | None, flag: dict) -> None:
        if not result:
            return
        try:
            async with httpx.AsyncClient(timeout=5.0) as c:
                r = await c.put(f"{BASE_URL}/flags/{flag['id']}", json=result)
                r.raise_for_status()
            self.notify(f"Flag '{flag['key']}' updated ✨", timeout=3)
        except Exception as exc:
            self.notify(f"Update failed: {exc}", severity="error")

    async def _on_config_edited(self, result: dict | None, config: dict) -> None:
        if not result:
            return
        try:
            async with httpx.AsyncClient(timeout=5.0) as c:
                r = await c.put(f"{BASE_URL}/configs/{config['id']}", json=result)
                r.raise_for_status()
            self.notify(f"Config '{config['key']}' updated ✨", timeout=3)
        except Exception as exc:
            self.notify(f"Update failed: {exc}", severity="error")

    # ------------------------------------------------------------------
    # WebSocket listener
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

                        if entity == "feature_flag":
                            flags = await self._get_flags()
                            self._flag_ids   = [f["id"] for f in flags]
                            self._flag_data  = flags
                            self.query_one(FlagList).load(flags)
                        elif entity == "remote_config":
                            configs = await self._get_configs()
                            self._config_ids   = [c["id"] for c in configs]
                            self._config_data  = configs
                            self.query_one(ConfigList).load(configs)

                        self.notify(
                            f"[{event}] {entity.replace('_', ' ')}",
                            timeout=2,
                        )
            except Exception:
                ws_bar.set_disconnected()
                await asyncio.sleep(3)


if __name__ == "__main__":
    FeatureFlagManagerApp().run()
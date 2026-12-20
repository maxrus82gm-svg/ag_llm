"""Assemble the Studio page and its inline assets at import time."""
from hashlib import sha256
from pathlib import Path

from .blueprint_ui import install_blueprint_ui


_ASSETS = Path(__file__).with_name("ui_assets")
_BOUNDARY = "\n/* UI assembly boundary */\n"

# The CSS cascade and the single Studio script keep their original order.
# A repeated path supplies its next section, delimited by _BOUNDARY.
_STYLES = (
    "styles/base.css",
    "styles/chat.css",
    "styles/base.css",
    "styles/evm.css",
    "styles/chat.css",
    "styles/responsive.css",
    "styles/evm.css",
    "styles/responsive.css",
    "styles/chat.css",
    "styles/responsive.css",
    "styles/chat.css",
    "styles/base.css",
    "styles/chat.css",
    "styles/evm.css",
    "styles/chat.css",
)
_SCRIPTS = (
    "operator.js",
    "evm/cards.js",
    "navigation.js",
    "evm/cards.js",
    "evm/profiles.js",
    "evm/api.js",
    "navigation.js",
    "chat/state.js",
    "chat/recovery.js",
    "chat/stream.js",
    "chat/recovery.js",
    "chat/state.js",
    "chat/composer.js",
    "chat/limits.js",
    "chat/composer.js",
    "chat/stream.js",
    "chat/recovery.js",
    "chat/send.js",
    "chat/history.js",
    "chat/dialogs.js",
    "chat/history.js",
    "chat/viewport.js",
    "chat/history.js",
    "chat/model_picker.js",
    "chat/model_selection.js",
    "chat/dialogs.js",
    "chat/history.js",
    "chat/dialogs.js",
    "startup.js",
)


def _read_asset(name: str) -> str:
    return (_ASSETS / name).read_text(encoding="utf-8")


def _join_assets(order: tuple[str, ...]) -> str:
    sections = {}
    for name in dict.fromkeys(order):
        parts = _read_asset(name).split(_BOUNDARY)
        expected = order.count(name)
        if len(parts) != expected:
            raise ValueError(f"{name}: expected {expected} UI sections, got {len(parts)}")
        sections[name] = iter(parts)
    return "".join(next(sections[name]) for name in order)


def _assemble_page() -> str:
    page = _read_asset("index.html")
    for marker, order in (("<!-- UI_STYLES -->\n", _STYLES), ("<!-- UI_SCRIPT -->\n", _SCRIPTS)):
        if page.count(marker) != 1:
            raise ValueError(f"Expected one UI placeholder {marker.strip()}")
        page = page.replace(marker, _join_assets(order), 1)
    return install_blueprint_ui(page)


INDEX_HTML = _assemble_page()
UI_VERSION = sha256(INDEX_HTML.encode("utf-8")).hexdigest()[:12]
INDEX_HTML = INDEX_HTML.replace("__WA_UI_VERSION__", UI_VERSION)

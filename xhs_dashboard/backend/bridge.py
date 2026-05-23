"""Bridge to existing XHS automation scripts. Handles sys.path and imports."""
import sys
import os
import json
import threading

from config import CDP_SCRIPTS_DIR, USER_SCRIPTS_DIR, DUAL_STATE_FILE, SINGLE_STATE_FILE

# Setup sys.path (idempotent)
for p in [CDP_SCRIPTS_DIR, USER_SCRIPTS_DIR]:
    if p not in sys.path:
        sys.path.insert(0, p)

# Core CDP classes from site-packages
from cdp_publish import XiaohongshuPublisher  # noqa: E402
from chrome_launcher import (                 # noqa: E402
    ensure_chrome, launch_chrome, kill_chrome,
    restart_chrome, is_port_open, get_chrome_path,
)

# Cover generation from user scripts
from xhs_cover_gen import (                   # noqa: E402
    generate as _generate_cover,
    generate_multi_cards,
)
COVER_STYLES = ["clean", "warm", "dark", "fresh", "xhs_red"]

# State file lock
_state_lock = threading.Lock()


def generate_cover(title, subtitle="", points=None, style="xhs_red", out=""):
    """Generate a cover image. Returns path to PNG."""
    return _generate_cover(title, subtitle=subtitle, points=points, style=style, out=out)


def load_json_state(path):
    """Load a JSON array from file. Returns empty list if file missing."""
    if not os.path.exists(path):
        return []
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json_state(path, data):
    """Save data as JSON array to file (thread-safe)."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with _state_lock:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)


def load_dual_state():
    """Load dual-account dedup state (set of feed IDs)."""
    return set(load_json_state(DUAL_STATE_FILE))


def save_dual_state(ids):
    """Save dual-account dedup state."""
    save_json_state(DUAL_STATE_FILE, sorted(ids))


def load_single_state():
    """Load single-account dedup state (set of feed IDs)."""
    return set(load_json_state(SINGLE_STATE_FILE))


def save_single_state(ids):
    """Save single-account dedup state."""
    save_json_state(SINGLE_STATE_FILE, sorted(ids))

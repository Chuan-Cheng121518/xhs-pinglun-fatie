"""Cover image generation service."""
import os
import uuid

from bridge import generate_cover as _gen, COVER_STYLES
from config import COVERS_DIR


def run_cover_generation(title: str, subtitle: str = "", points: list[str] | None = None,
                         style: str = "xhs_red") -> tuple[str, str]:
    """Generate a cover image. Returns (file_path, url_path)."""
    os.makedirs(COVERS_DIR, exist_ok=True)
    if style not in COVER_STYLES:
        style = "xhs_red"

    fname = f"{uuid.uuid4().hex[:12]}_{style}.png"
    out_path = os.path.join(COVERS_DIR, fname)
    _gen(title, subtitle=subtitle, points=points or [], style=style, out=out_path)
    return out_path, f"/covers/{fname}"

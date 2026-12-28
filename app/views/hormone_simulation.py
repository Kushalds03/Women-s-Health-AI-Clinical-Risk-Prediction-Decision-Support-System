"""Original Her Health interactive Hormone Simulation dashboard view."""

from __future__ import annotations

import re
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from app.views import cycle_simulation


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


def _build_dir() -> Path:
    return _repo_root() / "her-health-dashboard" / "dist"


def _read_react_embed_html() -> str | None:
    build_dir = _build_dir()
    index_file = build_dir / "index.html"
    if not index_file.exists():
        return None

    try:
        index_html = index_file.read_text(encoding="utf-8")
    except OSError:
        return None

    script_match = re.search(r'<script[^>]+src="([^"]+)"', index_html)
    css_match = re.search(r'<link[^>]+rel="stylesheet"[^>]+href="([^"]+)"', index_html)
    if script_match is None or css_match is None:
        return None

    js_rel = script_match.group(1).lstrip("/")
    css_rel = css_match.group(1).lstrip("/")
    js_file = build_dir / js_rel
    css_file = build_dir / css_rel
    if not js_file.exists() or not css_file.exists():
        return None

    try:
        app_js = js_file.read_text(encoding="utf-8")
        app_css = css_file.read_text(encoding="utf-8")
    except OSError:
        return None

    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <style>
      html, body {{
        margin: 0;
        padding: 0;
        background: transparent;
      }}
      #root {{
        min-height: 100vh;
      }}
      {app_css}
    </style>
  </head>
  <body>
    <div id="root"></div>
    <script type="module">
      {app_js}
    </script>
  </body>
</html>
"""


def render() -> None:
    """Render the original Hormone Simulation dashboard intact."""
    react_html = _read_react_embed_html()
    if react_html is not None:
        components.html(react_html, height=980, scrolling=True)
        return

    st.info("Showing built-in Python Cycle Simulation fallback (`her-health-dashboard/dist` not found).")
    cycle_simulation.render()

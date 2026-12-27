"""Visual tokens for PasteQuill's desktop surfaces.

The palette is built around a simple idea borrowed from the tools we admire:
let the content be the interface. The ink is quiet, the spacing is generous,
and colour is reserved for things that mean something:

* apricot is the quill: selection, search matches and pinned clips;
* green is only used for the "local / offline" guarantee;
* coral-red is only used for errors.

Keeping colour semantic (rather than decorative) is what makes the window feel
calm at a glance and still obvious when something needs attention.
"""

from __future__ import annotations

# -- surfaces ---------------------------------------------------------------
BG = "#111318"
SURFACE_HOVER = "#1B202A"
SEARCH_BG = "#1A1F29"
SEARCH_BORDER = "#3C4557"
TILE_BG = "#1B212C"
TILE_BORDER = "#2A3342"
SELECT_TILE_BG = "#3A2B22"
SELECT_TILE_BORDER = "#604233"
CHIP_BG = "#171C25"
CHIP_BORDER = "#2A3240"

# -- ink --------------------------------------------------------------------
FG = "#F1ECE5"
FG_STRONG = "#FFFDF9"
FG_SOFT = "#D6D0C7"
MUTED = "#9AA2B1"
FAINT = "#6B7485"
TILE_LABEL = "#8A94A6"
SELECT_TILE_LABEL = "#FFD0A8"
META_SELECTED = "#D8C4B5"

# -- meaning ----------------------------------------------------------------
ACCENT = "#FFA36C"
ACCENT_BRIGHT = "#FFC495"
ACCENT_INK = "#2A160D"
SELECT_BG = "#2A211C"
SELECT_BORDER = "#50392B"
PIN_BG = "#FFA36C"
PIN_FG = "#2A160D"
SUCCESS = "#77D6A1"
DANGER = "#FF8D82"

# -- structure --------------------------------------------------------------
BORDER = "#262C38"
FOOTER_LINE = "#222833"
KEYCAP_BG = "#1B202A"
KEYCAP_BORDER = "#313948"
KEYCAP_FG = "#B8C0CE"
SCROLL_TRACK = "#232A36"
SCROLL_THUMB = "#6A5548"

# -- typography -------------------------------------------------------------
# The first available family in each tuple is used. Microsoft YaHei UI and
# Segoe UI ship with Windows; the rest are graceful fallbacks for other systems.
UI_FONTS = (
    "Microsoft YaHei UI",
    "Microsoft YaHei",
    "Segoe UI Variable Text",
    "Segoe UI",
    "PingFang SC",
    "Noto Sans CJK SC",
    "DejaVu Sans",
)
LATIN_FONTS = (
    "Segoe UI Variable Display",
    "Segoe UI Semibold",
    "Segoe UI",
    "Inter",
    "Helvetica Neue",
    "Arial",
)
MONO_FONTS = (
    "Cascadia Mono",
    "Cascadia Code",
    "Consolas",
    "SF Mono",
    "DejaVu Sans Mono",
    "Courier New",
)

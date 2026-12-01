#!/usr/bin/env python3
"""Generates the pavver Aurorae window decoration from the Operator design system tokens.

Tokens and icons are read from the design system repository on GitHub at a pinned commit,
so the result does not depend on a local checkout.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import tomllib
import urllib.request
from pathlib import Path

DESIGN_SYSTEM = "https://raw.githubusercontent.com/pavver/operator-design-system/{ref}/{path}"
DESIGN_SYSTEM_REF = "35f1c3b589d0f45afb33ea01a6f5b9ee31733708"

THEME_ID = "pavver"
THEME_NAME = "pavver"

# Window button icons of the design system TitleBar (docs/components/title-bar.md).
DESIGN_SYSTEM_ICONS = {"close": "close", "minimize": "remove", "maximize": "crop_square",
                       "restore": "filter_none"}

# Title bar geometry in DU, the defaults of the design system TitleBar (docs/components/title-bar.md).
TITLE_HEIGHT_DU = 8.0  # row_compact
BUTTON_WIDTH_DU = 12.0
# Material glyphs fill different parts of their box, so each icon gets the size token that makes
# the glyphs look equally large: close and minimize fill about half the box, the squares about 3/4.
ICON_DU_TOKENS = {
    "close": "icon_large",
    "minimize": "icon_large",
    "maximize": "icon_small",
    "restore": "icon_small",
}
# The raised shadow of docs/foundations/elevation.md: `raised_shadow` wide, even on every side,
# `shadow` at 45% at the edge (28% for an inactive window), with this falloff.
SHADOW_WIDTH_TOKEN = "raised_shadow"
SHADOW_OFFSET = 0
SHADOW_ALPHA_ACTIVE = 0.45
SHADOW_ALPHA_INACTIVE = 0.28
# Share of the edge opacity at each share of the shadow width, close to a Gaussian blur.
SHADOW_FALLOFF = ((0.0, 1.0), (0.1, 0.75), (0.25, 0.45), (0.45, 0.2), (0.7, 0.06), (1.0, 0.0))

# The application icon on the left: Aurorae draws it to fit its button, so the button width sets its size.
MENU_ICON_DU_TOKEN = "icon_large"
MENU_EDGE_DU_TOKEN = "gutter"

CLOSE_HOVER_ALPHA = 0.22
CLOSE_PRESSED_ALPHA = 0.30


def fetch(url: str) -> str:
    with urllib.request.urlopen(url, timeout=30) as response:
        return response.read().decode("utf-8")


def icon_path(svg: str, url: str) -> tuple[str, tuple[float, float, float, float]]:
    view_box = re.search(r'viewBox="([^"]+)"', svg)
    paths = re.findall(r'<path d="([^"]+)"', svg)
    if not view_box or not paths:
        raise ValueError(f"unexpected icon SVG at {url}")
    x, y, w, h = (float(part) for part in view_box.group(1).split())
    return " ".join(paths), (x, y, w, h)


def px(du: float, du_points: float) -> int:
    value = du * du_points
    if value != int(value):
        raise ValueError(f"{du} DU is not a whole number of pixels")
    return int(value)


def color_alpha(color: str) -> tuple[str, float]:
    """`#RRGGBB` and the alpha of `#RRGGBBAA` (1 when absent), so a palette alpha weakens the shadow."""
    color = color.lstrip("#")
    alpha = int(color[6:8], 16) / 255 if len(color) == 8 else 1.0
    return "#" + color[:6], alpha


def rgb(color: str) -> str:
    color = color.lstrip("#")
    return ",".join(str(int(color[i:i + 2], 16)) for i in (0, 2, 4))


def rect(x: int, y: int, w: int, h: int, fill: str, opacity: float = 1.0) -> str:
    alpha = "" if opacity == 1.0 else f' fill-opacity="{opacity:g}"'
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"{alpha}/>'


def gradient_stops(color: str, alpha: float) -> str:
    return "".join(
        f'<stop offset="{offset:g}" stop-color="{color}" stop-opacity="{alpha * share:.4f}"/>'
        for offset, share in SHADOW_FALLOFF
    )


def shadow_frame(prefix: str, fill: str, color: str, alpha: float, title: int,
                 rim: str, r: int) -> tuple[list[str], list[str]]:
    """Nine frame elements: the shadow around the window and the title bar along the top.

    Each element is drawn in its own coordinates and moved apart on the canvas.
    The shadow is a rectangle the size of the window, moved down by SHADOW_OFFSET and faded over
    `r` pixels, built from linear gradients along the sides and radial ones at the corners.
    A 1 px rim lies just outside the window, inside the shadow area, so it outlines the window on dark
    backgrounds without becoming a border that shrinks the window.
    """
    dy = SHADOW_OFFSET
    pad_top, pad_bottom = r - dy, r + dy
    defs: list[str] = []
    parts: list[str] = []
    stops = gradient_stops(color, alpha)
    column = {"left": 0, "center": 1, "right": 2}
    origin_y = {"top": 0, "middle": pad_top + title + 10, "bottom": pad_top + title + 30}
    prefix_x = {"decoration": 0, "decoration-inactive": 3 * (r + 10)}[prefix]

    def linear(name: str, x1: float, y1: float, x2: float, y2: float) -> str:
        gid = f"{prefix}-{name}-gradient"
        defs.append(f'<linearGradient id="{gid}" gradientUnits="userSpaceOnUse" '
                    f'x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}">{stops}</linearGradient>')
        return f"url(#{gid})"

    def radial(name: str, cx: float, cy: float) -> str:
        gid = f"{prefix}-{name}-gradient"
        defs.append(f'<radialGradient id="{gid}" gradientUnits="userSpaceOnUse" '
                    f'cx="{cx:g}" cy="{cy:g}" r="{r}">{stops}</radialGradient>')
        return f"url(#{gid})"

    def element(name: str, col: str, row: str, body: str) -> None:
        x = prefix_x + column[col] * (r + 10)
        parts.append(f'<g id="{prefix}-{name}" transform="translate({x} {origin_y[row]})">{body}</g>')

    def box(x: float, y: float, w: float, h: float, paint: str) -> str:
        return f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" fill="{paint}"/>'

    top_height = pad_top + title
    edge = pad_top - 1  # the rim row just above the title bar
    # Top row: the corner of the shadow rectangle sits at (r, r) from the outer corner.
    element("topleft", "left", "top",
            box(0, 0, r, r, radial("topleft", r, r))
            + box(0, r, r, top_height - r, linear("topleft-side", r, 0, 0, 0))
            + box(r - 1, edge, 1, top_height - edge, rim))
    element("top", "center", "top",
            box(0, 0, 1, pad_top, linear("top", 0, r, 0, 0)) + box(0, edge, 1, 1, rim)
            + box(0, pad_top, 1, title, fill))
    element("topright", "right", "top",
            box(0, 0, r, r, radial("topright", 0, r))
            + box(0, r, r, top_height - r, linear("topright-side", 0, 0, r, 0))
            + box(0, edge, 1, top_height - edge, rim))
    element("left", "left", "middle", box(0, 0, r, 1, linear("left", r, 0, 0, 0)) + box(r - 1, 0, 1, 1, rim))
    element("center", "center", "middle", box(0, 0, 1, 1, fill))
    element("right", "right", "middle", box(0, 0, r, 1, linear("right", 0, 0, r, 0)) + box(0, 0, 1, 1, rim))
    element("bottomleft", "left", "bottom",
            box(0, 0, r, dy, linear("bottomleft-side", r, 0, 0, 0))
            + box(0, dy, r, r, radial("bottomleft", r, dy))
            + box(r - 1, 0, 1, 1, rim))
    element("bottom", "center", "bottom", box(0, 0, 1, pad_bottom, linear("bottom", 0, dy, 0, dy + r))
            + box(0, 0, 1, 1, rim))
    element("bottomright", "right", "bottom",
            box(0, 0, r, dy, linear("bottomright-side", 0, 0, r, 0))
            + box(0, dy, r, r, radial("bottomright", 0, dy))
            + box(0, 0, 1, 1, rim))
    return defs, parts


def svg_document(width: int, height: int, body: list[str]) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">\n' + "\n".join(body) + "\n</svg>\n"
    )


def glyph_bottom(path: str, box: tuple[float, float, float, float]) -> float:
    """Lowest y of a rectangle-like path that starts at its bottom-left corner, as a fraction of the box height."""
    start = re.match(r"M(-?\d+(?:\.\d+)?)(-?\d+(?:\.\d+)?)", path)
    if not start:
        raise ValueError("glyph_bottom needs a path that starts with an absolute move")
    return (float(start.group(2)) - box[1]) / box[3]


def button(path: str, box: tuple[float, float, float, float], width: int, height: int, icon: int,
           states: dict[str, tuple[str, float, str]], bottom: float | None = None) -> str:
    """One element per state, each the full button size, stacked vertically.

    With `bottom`, the glyph is moved down so its lowest edge sits on that y instead of being centered.
    """
    vx, vy, vw, vh = box
    scale = icon / vw
    ix = (width - icon) / 2
    iy = (height - icon) / 2
    if bottom is not None:
        iy = bottom - glyph_bottom(path, box) * icon
    body = []
    for index, (state, (background, opacity, icon_color)) in enumerate(states.items()):
        top = index * (height + 10)
        body.append(
            f'<g id="{state}-center">'
            + rect(0, top, width, height, background, opacity)
            + f'<path transform="translate({ix:g} {top + iy:g}) scale({scale:g}) translate({-vx:g} {-vy:g})" '
            f'fill="{icon_color}" d="{path}"/>'
            + "</g>"
        )
    return svg_document(width, len(states) * (height + 10), body)


def generate(output: Path, ref: str) -> None:
    tokens_url = DESIGN_SYSTEM.format(ref=ref, path="tokens/tokens.toml")
    tokens = tomllib.loads(fetch(tokens_url))
    du_points = float(tokens["units"]["du_points"])
    dims = tokens["dimensions"]
    palette = tokens["themes"]["operator"]["dark"]
    animation = int(tokens["motion"]["state_color"])

    title = px(TITLE_HEIGHT_DU, du_points)
    button_width = px(BUTTON_WIDTH_DU, du_points)
    icon_sizes = {role: px(dims[token], du_points) for role, token in ICON_DU_TOKENS.items()}

    radius = px(dims[SHADOW_WIDTH_TOKEN], du_points)

    icons = {}
    for role, name in DESIGN_SYSTEM_ICONS.items():
        url = DESIGN_SYSTEM.format(ref=ref, path=f"tokens/icons/{name}.svg")
        icons[role] = icon_path(fetch(url), url)

    output.mkdir(parents=True, exist_ok=True)

    shadow, shadow_alpha = color_alpha(palette["shadow"])
    # The focused window gets the accent outline the design system uses for focus;
    # `border` vanishes on dark backgrounds, so other windows take `border_strong`.
    defs, active = shadow_frame("decoration", palette["surface"], shadow,
                                SHADOW_ALPHA_ACTIVE * shadow_alpha, title, palette["accent"], radius)
    more_defs, inactive = shadow_frame("decoration-inactive", palette["background"], shadow,
                                       SHADOW_ALPHA_INACTIVE * shadow_alpha, title,
                                       palette["border_strong"], radius)
    maximized_x = 6 * (radius + 10)
    decoration = (
        ["<defs>" + "".join(defs + more_defs) + "</defs>"]
        + active
        + inactive
        + [
            f'<g id="decoration-maximized-center">{rect(maximized_x, 0, 1, title, palette["surface"])}</g>',
            f'<g id="decoration-maximized-inactive-center">'
            f'{rect(maximized_x + 10, 0, 1, title, palette["background"])}</g>',
        ]
    )
    canvas_height = radius - SHADOW_OFFSET + title + 30 + radius + SHADOW_OFFSET
    (output / "decoration.svg").write_text(svg_document(maximized_x + 20, canvas_height, decoration))

    clear = (palette["surface"], 0.0)
    regular = {
        "active": (*clear, palette["icon"]),
        "hover": (palette["hover"], 1.0, palette["icon"]),
        "pressed": (palette["pressed"], 1.0, palette["icon"]),
        "inactive": (*clear, palette["icon_disabled"]),
        "deactivated": (*clear, palette["icon_disabled"]),
    }
    close = dict(regular)
    close["hover"] = (palette["error"], CLOSE_HOVER_ALPHA, palette["error"])
    close["pressed"] = (palette["error"], CLOSE_PRESSED_ALPHA, palette["error"])

    # Minimize sits on the bottom line of the maximize square, like an underscore.
    square_path, square_box = icons["maximize"]
    square_bottom = round((title - icon_sizes["maximize"]) / 2
                          + glyph_bottom(square_path, square_box) * icon_sizes["maximize"])
    for role in ("minimize", "maximize", "restore"):
        path, box = icons[role]
        bottom = square_bottom if role == "minimize" else None
        (output / f"{role}.svg").write_text(
            button(path, box, button_width, title, icon_sizes[role], regular, bottom))
    path, box = icons["close"]
    (output / "close.svg").write_text(button(path, box, button_width, title, icon_sizes["close"], close))

    (output / f"{THEME_ID}rc").write_text(
        "[General]\n"
        f"ActiveTextColor={rgb(palette['text_primary'])}\n"
        f"InactiveTextColor={rgb(palette['text_disabled'])}\n"
        "TitleAlignment=Left\n"
        "TitleVerticalAlignment=Center\n"
        f"Animation={animation}\n"
        "LeftButtons=\n"
        "RightButtons=IAX\n"
        "Shadow=true\n"
        "\n"
        "[Layout]\n"
        "BorderLeft=0\n"
        "BorderRight=0\n"
        "BorderBottom=0\n"
        "TitleEdgeTop=0\n"
        "TitleEdgeBottom=0\n"
        f"TitleEdgeLeft={px(dims[MENU_EDGE_DU_TOKEN], du_points)}\n"
        "TitleEdgeRight=0\n"
        "TitleEdgeTopMaximized=0\n"
        "TitleEdgeBottomMaximized=0\n"
        f"TitleEdgeLeftMaximized={px(dims[MENU_EDGE_DU_TOKEN], du_points)}\n"
        "TitleEdgeRightMaximized=0\n"
        f"TitleBorderLeft={px(dims['gutter'], du_points)}\n"
        f"TitleBorderRight={px(dims['gutter'], du_points)}\n"
        f"TitleHeight={title}\n"
        f"ButtonWidth={button_width}\n"
        f"ButtonWidthMenu={px(dims[MENU_ICON_DU_TOKEN], du_points)}\n"
        f"ButtonHeight={title}\n"
        "ButtonSpacing=0\n"
        "ButtonMarginTop=0\n"
        "ExplicitButtonSpacer=0\n"
        f"PaddingTop={radius - SHADOW_OFFSET}\n"
        f"PaddingBottom={radius + SHADOW_OFFSET}\n"
        f"PaddingLeft={radius}\n"
        f"PaddingRight={radius}\n"
    )

    metadata = {
        "KPackageStructure": "aurorae",
        "KPlugin": {
            "Authors": [{"Name": "pavver"}],
            "Category": "Plasma 6 Window Decorations",
            "Description": "pavver window decoration from the Operator design system",
            "EnabledByDefault": True,
            "Id": THEME_ID,
            "License": "GPL-3.0-or-later",
            "Name": THEME_NAME,
            "ServiceTypes": ["aurorae"],
            "Version": "1.0",
        },
        "X-Pavver-DesignSystemRef": ref,
    }
    (output / "metadata.json").write_text(json.dumps(metadata, indent=4) + "\n")
    (output / "metadata.desktop").write_text(
        "[Desktop Entry]\n"
        f"Name={THEME_NAME}\n"
        f"X-KDE-PluginInfo-Name={THEME_ID}\n"
        "X-KDE-PluginInfo-Author=pavver\n"
        "X-KDE-PluginInfo-License=GPL-3.0-or-later\n"
        "X-KDE-PluginInfo-Version=1.0\n"
        "X-KDE-PluginInfo-EnabledByDefault=true\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(__file__).resolve().parent / "theme")
    parser.add_argument("--ref", default=DESIGN_SYSTEM_REF, help="design system commit or tag")
    args = parser.parse_args()
    generate(args.output, args.ref)
    print(f"Generated the window decoration in {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

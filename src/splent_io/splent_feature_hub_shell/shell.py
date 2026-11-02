"""What the hub shell's layout reads besides theme's site object and tokens.

The name, the logo, the tagline, the icons and the brand's colours are
theme's (``site``, ``theme_tokens``). The shell adds what theme has no key
for, from its own parameters: the compact logo of a phone's header, the
footer's credits, the repository the hub's code lives in and the release it
runs. Everything here is plain data or a pure function of it, which the
templates read through the ``hub_shell`` object (``context``).
"""

import os
import re
from urllib.parse import urlsplit

from markupsafe import Markup

#: The layout each of the framework's shells (layout/shells.py) resolves to
#: in a hub, unless the product names its own.
SHELLS = {
    "SPLENT_SHELL_APP": "hub_shell/app.html",
    "SPLENT_SHELL_PUBLIC": "hub_shell/public.html",
}

#: The forges the shell knows a repository's releases on, by host: the name
#: it says the repository is on, the icon of its footer link, and where a
#: release's notes are. Any other host is taken for a Forgejo or a Gitea,
#: whose releases live where GitHub's do.
FORGES = {
    "github.com": ("GitHub", "github", "/releases/tag/{tag}"),
    "gitlab.com": ("GitLab", "gitlab", "/-/releases/{tag}"),
}
OTHER_FORGE = (None, "code", "/releases/tag/{tag}")

#: theme's tokens the skin draws the brand with, written into the page as
#: --hub-brand-<name> (font_body as --hub-brand-font-body).
BRAND_TOKENS = ("primary", "primary_contrast", "accent", "font_body", "radius")
# What would let a token's value end its declaration or the block.
_UNSAFE = re.compile(r"[;{}<>]")

# The lightest surface the dark theme draws text on (--hub-gray-200 in
# hub_shell.css), and what text has to reach on it (WCAG AA).
DARK_SURFACE = (38, 39, 47)
READABLE_CONTRAST = 4.5
_HEX = re.compile(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})")
_RGB = re.compile(
    r"rgba?\(\s*(\d{1,3})[\s,]+(\d{1,3})[\s,]+(\d{1,3})\s*(?:[,/][^)]*)?\)"
)
_HREF = re.compile(r'href="([^"]*)"')


def _untranslated(text: str, **values) -> str:
    """gettext's signature, for a caller with no Babel (the unit tests)."""
    return text % values if values else text


def point_the_shells(app) -> None:
    """Make the shell's layouts the app's two shells, unless the product
    names its own (its config.py, or SPLENT_SHELL_* in the environment,
    which is where [tool.splent.config] lands)."""
    for key, template in SHELLS.items():
        if not (app.config.get(key) or os.getenv(key)):
            app.config[key] = template


def rgb(colour) -> str:
    """``"27, 132, 255"`` for ``#1b84ff``, ``#18f`` or ``rgb(27 132 255)``;
    ``""`` for a colour written any other way, which the skin then draws
    without its translucent tones rather than in a wrong one."""
    value = str(colour or "").strip()
    found = _HEX.fullmatch(value)
    if found:
        digits = found.group(1)
        if len(digits) == 3:
            digits = "".join(digit * 2 for digit in digits)
        return ", ".join(str(int(digits[i : i + 2], 16)) for i in (0, 2, 4))
    found = _RGB.fullmatch(value)
    if found and all(int(part) <= 255 for part in found.groups()):
        return ", ".join(found.groups())
    return ""


def _luminance(channels) -> float:
    """WCAG 2's relative luminance of an (r, g, b)."""

    def linear(channel):
        value = channel / 255
        return value / 12.92 if value <= 0.03928 else ((value + 0.055) / 1.055) ** 2.4

    red, green, blue = (linear(channel) for channel in channels)
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def on_dark(colour) -> str:
    """The r, g, b of COLOUR mixed with as little white as it takes to read on
    every surface of the dark theme, as :func:`rgb` writes them. A brand is the
    product's, so its dark tone cannot be written down in the stylesheet. ``""``
    for a colour written in a way :func:`rgb` does not read."""
    written = rgb(colour)
    if not written:
        return ""
    channels = [int(part) for part in written.split(", ")]
    behind = _luminance(DARK_SURFACE)
    for step in range(21):
        mixed = [round(c + (255 - c) * step / 20) for c in channels]
        if (_luminance(mixed) + 0.05) / (behind + 0.05) >= READABLE_CONTRAST:
            return ", ".join(str(part) for part in mixed)
    return "255, 255, 255"


def brand_css(tokens) -> Markup:
    """The ``:root`` block of the brand the skin reads: the tokens of
    :data:`BRAND_TOKENS`, as ``--hub-brand-<name>``, the r, g, b of the primary
    and the accent, and their tones for the dark theme (:func:`on_dark`).

    Only these, and not theme's whole block: a feature's stylesheet that
    reads theme's --brand-* keeps, in the app shell, the fallbacks it was
    written with there.
    """
    tokens = tokens or {}
    lines = []
    for name in BRAND_TOKENS:
        value = _UNSAFE.sub("", str(tokens.get(name) or "")).strip()
        if value:
            lines.append(f"  --hub-brand-{name.replace('_', '-')}: {value};")
    for name in ("primary", "accent"):
        lines.append(f"  --hub-brand-{name}-rgb: {rgb(tokens.get(name))};")
        dark = on_dark(tokens.get(name))
        if dark:
            lines.append(f"  --hub-brand-{name}-on-dark: rgb({dark});")
            lines.append(f"  --hub-brand-{name}-on-dark-rgb: {dark};")
    return Markup(":root {\n" + "\n".join(lines) + "\n}")


def copyright_years(value: str, today=None) -> str:
    """The years of the footer's copyright: HUB_SHELL_FOOTER_YEAR as it is,
    or, a single year before this one, the span from it to this year
    (2025 becomes 2025–2026), so the footer never says a past year alone
    (UXA-07). Empty stays empty."""
    from datetime import date

    value = (value or "").strip()
    current = (today or date.today()).year
    if re.fullmatch(r"[0-9]{4}", value) and int(value) < current:
        return f"{value}–{current}"
    return value.replace("-", "–")


def repository(url: str, gettext=_untranslated):
    """The footer's link to the hub's source code, or None without one.

    ``{"url", "label", "icon", "forge", "releases"}``, where ``releases``
    is the address of a release's notes with ``{tag}`` in it."""
    url = (url or "").strip().rstrip("/")
    if not url:
        return None
    host = (urlsplit(url).hostname or "").lower().removeprefix("www.")
    forge, icon, releases = FORGES.get(host, OTHER_FORGE)
    return {
        "url": url,
        "label": (
            gettext("Repository on %(forge)s", forge=forge)
            if forge
            else gettext("Source code")
        ),
        "icon": icon,
        "forge": forge,
        "releases": url + releases,
    }


def release(version: str, source=None, gettext=_untranslated):
    """The release the sidebar shows, or None when the site cannot tell it.

    ``{"tag", "url", "title"}``. The tag carries the v of a release tag
    (v2.12.1) whether the version does or not; it links to the release's
    notes when the repository (``source``, from :func:`repository`) is
    known."""
    version = (version or "").strip()
    if version in ("", "unknown"):
        return None
    tag = version if version.startswith("v") else f"v{version}"
    if not source:
        return {"tag": tag, "url": None, "title": None}
    return {
        "tag": tag,
        "url": source["releases"].format(tag=tag),
        "title": (
            gettext("View source code in %(forge)s", forge=source["forge"])
            if source["forge"]
            else gettext("View source code")
        ),
    }


def _field(obj, name):
    """An attribute of a menu entry or section, or its key when it is a dict."""
    return obj.get(name) if isinstance(obj, dict) else getattr(obj, name, None)


def slot_beyond_menus(slot: str, sections) -> Markup:
    """What the hooks in ``slot`` draw, but for the entries already in the
    menu registry's ``sections``.

    A feature that registers its entry keeps its hook for a minor, and
    others have only the hook, so the administration is drawn from both
    (hub_shell/app.html): an entry whose every address the registry shows
    is left out. The markup is the hooks' own.
    """
    from splent_framework.hooks import template_hooks

    shown = {
        _field(entry, "url")
        for section in sections
        for entry in (_field(section, "entries") or ())
    } - {None, ""}
    drawn = []
    for hook in template_hooks.get_template_hooks(slot):
        html = hook() or ""
        addresses = set(_HREF.findall(html))
        if addresses and addresses <= shown:
            continue
        drawn.append(html)
    return Markup("\n".join(drawn))

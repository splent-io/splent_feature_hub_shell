"""The chrome's icons: every Phosphor icon hub_shell/_icons.html names is in
the sprite frontend/webpack.extra.js builds, or the chrome would point a
<use> at a symbol that is not there and draw nothing."""

import re
from pathlib import Path

import pytest

PACKAGE = Path(__file__).resolve().parents[2]
ICONS_TEMPLATE = PACKAGE / "templates" / "hub_shell" / "_icons.html"
# The feature's root: src/<org>/<feature>/ up three.
WEBPACK_EXTRA = PACKAGE.parents[2] / "frontend" / "webpack.extra.js"


def _named_by_the_template() -> set[str]:
    text = ICONS_TEMPLATE.read_text()
    tables = re.findall(r"\{%-? set CHROME_\w*ICONS = (\{.*?\}) -?%\}", text, re.S)
    return {
        phosphor
        for table in tables
        for phosphor in re.findall(r':\s*"([a-z-]+)"', table)
    }


def _built_into_the_sprite() -> set[str]:
    text = WEBPACK_EXTRA.read_text()
    block = re.search(r"const ICONS = \[(.*?)\];", text, re.S).group(1)
    return set(re.findall(r'"([a-z-]+)"', block))


def test_the_template_names_the_icons_of_both_tables():
    named = _named_by_the_template()

    assert {"file-magnifying-glass", "magnifying-glass", "sign-in"} <= named


@pytest.mark.skipif(
    not WEBPACK_EXTRA.is_file(), reason="frontend/ travels with the sources only"
)
def test_every_icon_the_chrome_draws_is_in_the_sprite():
    missing = _named_by_the_template() - _built_into_the_sprite()

    assert not missing, f"not in ICONS of frontend/webpack.extra.js: {sorted(missing)}"

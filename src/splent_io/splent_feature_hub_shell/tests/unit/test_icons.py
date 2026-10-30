"""The chrome's icons: drawn by the server with the framework's icon(),
from the set splent_feature_icons registers, never by hand and never
through a sprite or a script of the shell's own."""

from pathlib import Path

PACKAGE = Path(__file__).resolve().parents[2]
TEMPLATES = PACKAGE / "templates" / "hub_shell"


def test_the_chrome_draws_with_icon():
    macro = (TEMPLATES / "_icons.html").read_text()

    assert "icon(name or 'circle'" in macro
    assert "<use" not in macro and "data-feather" not in macro


def test_no_template_of_the_shell_draws_an_svg_by_hand():
    drawn = [
        path.name
        for path in TEMPLATES.rglob("*.html")
        if "<svg" in path.read_text() or "<path" in path.read_text()
    ]

    assert not drawn, f"draw these with icon(): {drawn}"

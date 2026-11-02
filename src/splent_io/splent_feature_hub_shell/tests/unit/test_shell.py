"""The shell's helpers (shell.py): the brand's r, g, b, the repository and
the release the footer and the sidebar link, the layouts it gives the
framework's shells, and the administration slot without what the menu
registry already draws."""

import pytest

from splent_io.splent_feature_hub_shell import shell


@pytest.mark.parametrize(
    "colour, expected",
    [
        ("#1b84ff", "27, 132, 255"),
        ("#1B84FF", "27, 132, 255"),
        ("#18f", "17, 136, 255"),
        ("rgb(27, 132, 255)", "27, 132, 255"),
        ("rgb(27 132 255 / .5)", "27, 132, 255"),
        ("rgba(27,132,255,0.5)", "27, 132, 255"),
    ],
)
def test_the_brand_colour_as_r_g_b(colour, expected):
    assert shell.rgb(colour) == expected


@pytest.mark.parametrize(
    "colour", ["", None, "blue", "oklch(70% 0.1 250)", "#12345", "rgb(300, 0, 0)"]
)
def test_a_colour_written_otherwise_gives_nothing(colour):
    """The skin then draws without the translucent tones, not in a wrong one."""
    assert shell.rgb(colour) == ""


def test_the_brand_the_skin_reads():
    css = shell.brand_css(
        {
            "primary": "#1b84ff",
            "primary_contrast": "#ffffff",
            "accent": "#287fb9",
            "font_body": "'Inter', system-ui, sans-serif",
            "radius": ".475rem",
            "text": "#071437",
            "font_url": "https://fonts.example.org/inter.css",
        }
    )

    assert css == (
        ":root {\n"
        "  --hub-brand-primary: #1b84ff;\n"
        "  --hub-brand-primary-contrast: #ffffff;\n"
        "  --hub-brand-accent: #287fb9;\n"
        "  --hub-brand-font-body: 'Inter', system-ui, sans-serif;\n"
        "  --hub-brand-radius: .475rem;\n"
        "  --hub-brand-primary-rgb: 27, 132, 255;\n"
        "  --hub-brand-primary-on-dark: rgb(50, 144, 255);\n"
        "  --hub-brand-primary-on-dark-rgb: 50, 144, 255;\n"
        "  --hub-brand-accent-rgb: 40, 127, 185;\n"
        "  --hub-brand-accent-on-dark: rgb(83, 153, 199);\n"
        "  --hub-brand-accent-on-dark-rgb: 83, 153, 199;\n"
        "}"
    )


def test_a_token_cannot_end_the_block():
    """A value typed in the Appearance editor stays one declaration."""
    css = shell.brand_css({"primary": "red;} body { display: none"})

    assert "--hub-brand-primary: red body  display: none;" in css
    assert css.count("{") == 1 and css.count("}") == 1


def test_a_repository_on_github():
    source = shell.repository("https://github.com/diverso-lab/uvlhub/")

    assert source == {
        "url": "https://github.com/diverso-lab/uvlhub",
        "label": "Repository on GitHub",
        "icon": "github",
        "forge": "GitHub",
        "releases": "https://github.com/diverso-lab/uvlhub/releases/tag/{tag}",
    }


def test_a_repository_on_gitlab_links_its_releases_where_gitlab_has_them():
    source = shell.repository("https://gitlab.com/group/hub")

    assert source["label"] == "Repository on GitLab"
    assert source["releases"] == "https://gitlab.com/group/hub/-/releases/{tag}"


def test_a_repository_on_another_forge():
    """A Forgejo or a Gitea, whose releases live where GitHub's do."""
    source = shell.repository("https://git.splent.io/splent-io/filehub_splent")

    assert source["label"] == "Source code"
    assert source["icon"] == "code"
    assert source["forge"] is None
    assert source["releases"].endswith("/filehub_splent/releases/tag/{tag}")


def test_no_repository():
    assert shell.repository("") is None
    assert shell.repository(None) is None


def test_the_labels_go_through_gettext():
    def gettext(text, **values):
        return "[" + (text % values if values else text) + "]"

    source = shell.repository("https://github.com/a/b", gettext=gettext)

    assert source["label"] == "[Repository on GitHub]"
    assert shell.release("1.0.0", source, gettext=gettext)["title"] == (
        "[View source code in GitHub]"
    )


@pytest.mark.parametrize("version", ["2.12.1", "v2.12.1"])
def test_the_release_carries_the_v_of_its_tag(version):
    source = shell.repository("https://github.com/diverso-lab/uvlhub")

    found = shell.release(version, source)

    assert found == {
        "tag": "v2.12.1",
        "url": "https://github.com/diverso-lab/uvlhub/releases/tag/v2.12.1",
        "title": "View source code in GitHub",
    }


def test_a_release_without_a_repository_is_shown_unlinked():
    assert shell.release("0.0.1") == {"tag": "v0.0.1", "url": None, "title": None}


@pytest.mark.parametrize("version", ["", "unknown", None])
def test_a_site_that_cannot_tell_its_release_shows_none(version):
    assert shell.release(version) is None


class _App:
    def __init__(self, **config):
        self.config = dict(config)


def test_the_shell_points_both_shells_at_its_layouts(monkeypatch):
    for key in shell.SHELLS:
        monkeypatch.delenv(key, raising=False)
    app = _App()

    shell.point_the_shells(app)

    assert app.config == {
        "SPLENT_SHELL_APP": "hub_shell/app.html",
        "SPLENT_SHELL_PUBLIC": "hub_shell/public.html",
    }


def test_a_layout_the_product_names_is_kept(monkeypatch):
    monkeypatch.delenv("SPLENT_SHELL_APP", raising=False)
    monkeypatch.setenv("SPLENT_SHELL_PUBLIC", "public_base.html")
    app = _App(SPLENT_SHELL_APP="mine.html")

    shell.point_the_shells(app)

    assert app.config == {"SPLENT_SHELL_APP": "mine.html"}


@pytest.fixture
def admin_slot():
    """Two entries a feature still draws in a slot of its own: one the menu
    registry has too, one it has not."""
    from splent_framework.hooks.template_hooks import (
        register_template_hook,
        remove_template_hook,
    )

    def both():
        return '<li><a href="/admin/users">Users</a></li>'

    def only_here():
        return '<li><a href="/admin/backups">Backups</a></li>'

    register_template_hook("hub_shell.test.admin", both)
    register_template_hook("hub_shell.test.admin", only_here)
    yield "hub_shell.test.admin"
    remove_template_hook("hub_shell.test.admin", both)
    remove_template_hook("hub_shell.test.admin", only_here)


def test_the_slot_leaves_out_what_the_registry_draws(admin_slot):
    sections = [{"key": "admin", "entries": [{"url": "/admin/users"}]}]

    drawn = shell.slot_beyond_menus(admin_slot, sections)

    assert "/admin/backups" in drawn
    assert "/admin/users" not in drawn


@pytest.mark.parametrize(
    "colour", ["#1f6fa3", "#000000", "#003366", "#0b6fe0", "#e0e0e0"]
)
def test_a_brand_colour_reads_on_the_dark_theme(colour):
    channels = [int(part) for part in shell.on_dark(colour).split(", ")]
    behind = shell._luminance(shell.DARK_SURFACE)

    assert (shell._luminance(channels) + 0.05) / (
        behind + 0.05
    ) >= shell.READABLE_CONTRAST


def test_a_brand_colour_that_already_reads_stays_as_it_is():
    assert shell.on_dark("#ffffff") == "255, 255, 255"
    assert shell.on_dark("#e0e0e0") == "224, 224, 224"


def test_a_colour_it_cannot_read_has_no_dark_tone():
    assert shell.on_dark("hsl(10 20% 30%)") == ""

    css = shell.brand_css({"accent": "hsl(10 20% 30%)"})

    assert "--hub-brand-accent-on-dark" not in css


def test_the_brand_says_its_dark_tones():
    css = shell.brand_css({"accent": "#1f6fa3"})

    assert "--hub-brand-accent-on-dark: rgb(" in css
    assert "--hub-brand-accent-on-dark-rgb: " in css

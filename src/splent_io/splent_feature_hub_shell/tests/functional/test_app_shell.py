"""The hub's application shell (hub_shell/app.html), which shell('app')
resolves to once the shell is installed.

The pages are rendered directly instead of through a route: the contract
under test belongs to the shell, not to any one page. Rendering still needs
a request context, since the shell reads the request to mark the current
menu entry and calls url_for.
"""

import re

import pytest
from flask import render_template_string

PAGE = (
    "{% extends shell('app') %}"
    "{% block title %}Rainfall readings{% endblock %}"
    "{% block content %}<p>The readings of a station.</p>{% endblock %}"
)


def _render(test_app, page=PAGE, path="/", **context):
    with test_app.test_request_context(path):
        return render_template_string(page, **context)


@pytest.fixture
def params(test_app, monkeypatch):
    """Set the shell's parameters for one test, as the boot would."""

    def _set(**values):
        for key, value in values.items():
            monkeypatch.setitem(test_app.config, key, value)

    return _set


def test_the_shell_is_the_apps(test_app):
    assert test_app.config["SPLENT_SHELL_APP"] == "hub_shell/app.html"
    assert test_app.config["SPLENT_SHELL_PUBLIC"] == "hub_shell/public.html"


def test_a_page_is_drawn_in_the_frame(test_app):
    html = _render(test_app)

    assert 'class="hub-sidebar"' in html
    assert 'class="hub-header"' in html
    assert 'class="hub-footer"' in html
    assert "<p>The readings of a station.</p>" in html
    # Its title in the band, and in <title> before the site's name.
    assert '<h1 class="hub-page-title">Rainfall readings</h1>' in html
    assert re.search(r"<title>Rainfall readings · [^<]+</title>", html)


def test_the_shell_loads_bootstrap_its_skin_and_its_script(test_app):
    html = _render(test_app)

    stylesheets = re.findall(r'<link rel="stylesheet" href="([^"]+)"', html)
    scripts = re.findall(r'<script src="([^"]+)"', html)
    # Bootstrap 5.3 and the skin, one bundled stylesheet, before any
    # feature's; AdminKit is gone.
    assert stylesheets[0].startswith("/hub_shell/dist/hub_shell.css")
    assert not [url for url in stylesheets if "adminkit" in url]
    # Bootstrap's JavaScript is in the shell's bundle, first.
    assert scripts[0].startswith("/hub_shell/dist/hub_shell.bundle.js")
    # Nothing from another site: no CDN, no Google Fonts.
    assert not [url for url in stylesheets + scripts if "//" in url]


def test_the_brand_is_themes(test_app, params):
    """theme's primary, its label, its accent, the font and the radius, as
    the shell's own variables, with the r, g, b of the two colours, which
    the skin reads for what Bootstrap draws translucent."""
    params(THEME_TOKENS={"primary": "#0f8b8d", "accent": "#0b6e70"})

    html = _render(test_app)

    brand = html.split('id="hub-brand">', 1)[1].split("</style>", 1)[0]
    assert "--hub-brand-primary: #0f8b8d;" in brand
    assert "--hub-brand-primary-rgb: 15, 139, 141;" in brand
    assert "--hub-brand-accent-rgb: 11, 110, 112;" in brand
    assert "--hub-brand-font-body:" in brand
    # Not theme's whole block: a feature's stylesheet that reads --brand-*
    # keeps its own fallbacks in the app shell.
    assert "--brand-" not in brand.replace("--hub-brand-", "")


def test_the_shell_never_links_themes_web_font(test_app, params):
    """theme's font_url points at Google Fonts unless the product says
    otherwise; the shell serves Inter itself and never links it."""
    params(THEME_TOKENS={"font_url": "https://fonts.googleapis.com/css2?family=Inter"})
    with test_app.test_request_context("/"):
        tokens = render_template_string("{{ theme_tokens | tojson }}")
    html = _render(test_app)

    assert "fonts.googleapis.com" in tokens
    assert "fonts.googleapis.com" not in html


def test_the_site_is_named_where_there_is_no_logo(test_app, params):
    params(SITE_NAME="Rainfall Hub", SITE_LOGO="", HUB_SHELL_LOGO_COMPACT="")

    html = _render(test_app)

    assert '<span class="hub-sidebar-name">Rainfall Hub</span>' in html
    assert '<span class="hub-header-name">Rainfall Hub</span>' in html


def test_the_logos_the_product_names(test_app, params):
    params(
        SITE_NAME="Rainfall Hub",
        SITE_LOGO="media/logos/rain-dark.svg",
        HUB_SHELL_LOGO_COMPACT="media/logos/rain.png",
    )

    html = _render(test_app)

    assert re.search(
        r'<img src="/static/media/logos/rain-dark.svg[^"]*" alt="Rainfall Hub"', html
    )
    assert re.search(
        r'<img src="/static/media/logos/rain.png[^"]*" alt="Rainfall Hub" height="30"',
        html,
    )
    assert "hub-sidebar-name" not in html


def test_the_footer_credits_and_the_repository(test_app, params):
    params(
        HUB_SHELL_FOOTER_YEAR="2025",
        HUB_SHELL_FOOTER_CREDITS="University of Somewhere",
        HUB_SHELL_REPOSITORY_URL="https://github.com/example/rainfall",
    )

    html = _render(test_app)

    footer = html.split('<footer class="hub-footer">', 1)[1]
    # A past year runs to this one, the © before it (UXA-07).
    from datetime import date

    assert (
        f'<span class="hub-footer-year">&copy; 2025–{date.today().year}</span>'
        in footer
    )
    assert "<span>University of Somewhere</span>" in footer
    assert 'href="https://github.com/example/rainfall"' in footer
    assert "<span>Repository on GitHub</span>" in footer


def test_the_credits_follow_the_language(test_app, params):
    params(
        HUB_SHELL_FOOTER_CREDITS="es:Universidad de Ninguna|en:University of Nowhere"
    )

    html = _render(test_app)

    assert "<span>University of Nowhere</span>" in html


def test_a_footer_without_parameters_says_nothing_of_its_own(test_app, params):
    params(
        HUB_SHELL_FOOTER_YEAR="",
        HUB_SHELL_FOOTER_CREDITS="",
        HUB_SHELL_REPOSITORY_URL="",
    )

    html = _render(test_app)

    footer = html.split('<footer class="hub-footer">', 1)[1]
    assert "hub-footer-year" not in footer
    assert 'class="hub-footer-link"' not in footer


def test_the_header_menu_draws_its_slot(test_app, monkeypatch):
    """Where explore puts the header's search box, with the button that opens
    it as a drawer on a phone. The slot holds this test's box alone, whatever
    the product's features put there."""
    from markupsafe import Markup

    every_slot = test_app.jinja_env.globals["render_template_hooks"]

    def slots(name):
        if name == "layout.header.menu":
            return Markup('<form class="hub-test-search" role="search"></form>')
        return every_slot(name)

    monkeypatch.setitem(test_app.jinja_env.globals, "render_template_hooks", slots)
    html = _render(test_app)

    menu = html.split('id="hub-header-menu">', 1)[1].split("</div>", 1)[0]
    assert '<form class="hub-test-search" role="search"></form>' in menu
    assert "data-hub-header-drawer-toggle" in html


def test_the_sidebar_comes_from_the_menu_registry(test_app):
    """auth registers Log in in the visitors' section of the registry."""
    html = _render(test_app, path="/somewhere")

    sidebar = html.split('<nav class="hub-sidebar-menu"', 1)[1].split("</nav>", 1)[0]
    assert '<a class="sidebar-link" href="/login"' in sidebar
    assert "Log in" in sidebar


def test_a_visitor_logs_in_from_the_header(test_app):
    # In words, not an icon alone (UXA-05).
    html = _render(test_app)

    header = html.split('<header class="hub-header">', 1)[1].split("</header>", 1)[0]
    link = re.search(
        r'<a class="hub-header-btn hub-header-account[^"]*" href="/login".*?</a>',
        header,
        re.S,
    )
    assert link, header
    assert '<span class="hub-header-label">Log in</span>' in link.group(0)


def test_the_messages_a_view_flashed(test_app):
    with test_app.test_request_context("/"):
        from flask import flash

        flash("Saved.", "success")
        flash("That failed.", "error")
        html = render_template_string(PAGE)

    assert 'class="alert alert-success alert-dismissible' in html
    assert 'role="status"' in html
    # An error is danger, and announced at once.
    assert 'class="alert alert-danger alert-dismissible' in html
    assert 'role="alert"' in html


def test_the_head_describes_the_page_for_search_and_shared_links(test_app):
    """It said the site's tagline on every page, linked no canonical and drew
    no card for a shared link."""
    html = _render(
        test_app,
        path="/doi/10.1/x/?tab=files",
        meta_description="Feature models of a product line.",
        canonical_url="http://localhost/doi/10.1/x/",
    )

    assert (
        '<meta name="description" content="Feature models of a product line.">' in html
    )
    assert html.count('rel="canonical"') == 1
    assert '<link rel="canonical" href="http://localhost/doi/10.1/x/">' in html
    assert '<meta property="og:url" content="http://localhost/doi/10.1/x/">' in html
    assert '<meta property="og:description" content="Feature models' in html


def test_a_page_that_is_not_one_links_no_canonical(test_app):
    html = _render(test_app, noindex=True)

    assert '<meta name="robots" content="noindex, nofollow">' in html
    assert 'rel="canonical"' not in html
    assert 'property="og:url"' not in html

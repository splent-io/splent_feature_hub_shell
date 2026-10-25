"""The hub's public shell (hub_shell/public.html) and its error pages.

The public pages are drawn in the application shell, where Bootstrap is
(theme's public shell has none), and every error has a page: the shell's
card for a 400, a 401 and a 500, theme's 404 dressed as the same card, and
a 403 inside the application shell, so the account keeps its sidebar.
"""

import re

from flask import render_template, render_template_string

PUBLIC_PAGE = (
    "{% extends shell('public') %}"
    "{% block title %}Team{% endblock %}"
    "{% block hero %}<div class='hub-test-hero'></div>{% endblock %}"
    "{% block content %}<div class='row'><div class='col-6'>Ada</div></div>{% endblock %}"
)


def test_a_public_page_is_drawn_in_the_app_shell(test_app):
    with test_app.test_request_context("/team"):
        html = render_template_string(PUBLIC_PAGE)

    assert 'class="hub-sidebar"' in html
    assert "<div class='row'><div class='col-6'>Ada</div></div>" in html
    # The title is the band's; the app shell has no hero.
    assert '<h1 class="hub-page-title">Team</h1>' in html
    assert "hub-test-hero" not in html


def test_a_public_page_gets_the_trail_it_hands_over(test_app):
    trail = [{"label": "Home", "url": "/"}, {"label": "Team", "url": None}]

    with test_app.test_request_context("/team"):
        html = render_template_string(PUBLIC_PAGE, breadcrumb=trail)

    crumbs = html.split('<div class="hub-breadcrumb">', 1)[1].split("</div>", 1)[0]
    assert '<li class="breadcrumb-item"><a href="/">Home</a></li>' in crumbs
    assert '<li class="breadcrumb-item active" aria-current="page">Team</li>' in crumbs


def _error_page(test_app, name):
    with test_app.test_request_context("/"):
        return render_template(name)


def test_the_error_card_asks_for_nothing_but_its_stylesheet(test_app):
    html = _error_page(test_app, "hub_shell/errors/500.html")

    stylesheets = re.findall(r'<link rel="stylesheet" href="([^"]+)"', html)
    assert len(stylesheets) == 1
    assert stylesheets[0].startswith("/hub_shell/dist/hub_shell_error.css")
    assert '<meta name="robots" content="noindex, nofollow">' in html
    assert 'class="hub-sidebar"' not in html
    # Its colours are theme's tokens.
    assert "--brand-primary:" in html


def test_each_error_has_its_card(test_app):
    for code, heading in (
        (400, "Bad Request"),
        (401, "Unauthorized"),
        (500, "Internal Server Error"),
    ):
        html = _error_page(test_app, f"hub_shell/errors/{code}.html")

        assert f'<p class="error-page__code" aria-hidden="true">{code}</p>' in html
        assert f'<h1 class="error-page__title">{heading}</h1>' in html
        assert '<a class="btn btn-primary" href="/">' in html


def test_the_framework_answers_a_500_with_the_card(test_app):
    """The framework renders 500.html by name, which the shell ships for a
    product that ships none."""
    from splent_framework.managers.error_handler_manager import ErrorHandlerManager

    with test_app.test_request_context("/"):
        html, status = ErrorHandlerManager._default_500(test_app, RuntimeError("x"))

    assert status == 500
    assert '<h1 class="error-page__title">Internal Server Error</h1>' in html


def test_an_address_that_leads_nowhere_wears_the_card(test_client):
    """theme answers the 404 in its public shell, where the shell registers
    its error stylesheet."""
    response = test_client.get("/hub-shell-no-such-page")

    assert response.status_code == 404
    html = response.data.decode()
    assert 'class="error-page"' in html
    assert "/hub_shell/dist/hub_shell_error.css" in html


def test_a_screen_the_account_cannot_open_keeps_the_sidebar(test_client, login):
    """theme's Appearance editor is for administrators; another account gets
    the 403 inside the application shell."""
    login()

    response = test_client.get("/admin/appearance")

    assert response.status_code == 403
    html = response.data.decode()
    assert 'class="hub-sidebar"' in html
    assert '<h1 class="h3 mb-3">Access denied</h1>' in html
    assert "Your account cannot open this screen." in html

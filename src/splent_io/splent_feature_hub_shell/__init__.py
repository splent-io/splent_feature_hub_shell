from splent_framework.blueprints.base_blueprint import create_blueprint

hub_shell_bp = create_blueprint(__name__)

# What the shell registers for the pages of its app shell, from the bundle
# the toolchain builds (assets/dist): the stylesheet, Bootstrap 5.3's from
# npm with the skin after it, and the script, which carries Bootstrap's
# JavaScript. The features' assets (100) and a product's skin (200) cascade
# after them.
APP_ASSETS = (
    ("css", "hub_shell.css", 10),
    ("js", "hub_shell.bundle.js", 10),
)


def init_feature(app):
    from splent_framework.assets.asset_registry import register_asset

    from splent_io.splent_feature_hub_shell.shell import point_the_shells

    point_the_shells(app)
    for kind, filename, order in APP_ASSETS:
        register_asset(
            kind,
            "hub_shell.assets",
            order=order,
            shell="app",
            subfolder="dist",
            filename=filename,
        )
    # The public site's pages are drawn in the app shell (shell('public')),
    # so the stylesheet public's home takes its two columns from comes there
    # too. Registered again for the app shell, the asset serves both; in a
    # product without public its route does not resolve and nothing loads.
    register_asset(
        "css",
        "public.assets",
        order=100,
        shell="app",
        subfolder="css",
        filename="home.css",
    )
    # theme's 404, the one page theme's public shell still draws in a hub,
    # wears the hub's error card. Registered as a skin is, so it comes after
    # theme's public.css.
    register_asset(
        "css",
        "hub_shell.assets",
        order=200,
        subfolder="dist",
        filename="hub_shell_error.css",
    )
    register_asset(
        "js",
        "hub_shell.assets",
        order=200,
        subfolder="js",
        filename="error_theme.js",
    )


def inject_context_vars(app):
    """``hub_shell``: what the shell's layout reads besides theme's site
    object and tokens (shell.py), from the shell's parameters."""
    from flask_babel import gettext
    from splent_framework.configuration.configuration import get_app_version
    from splent_framework.i18n import localized
    from splent_framework.params.runtime import param

    from splent_io.splent_feature_hub_shell import shell

    source = shell.repository(
        param("hub_shell", "HUB_SHELL_REPOSITORY_URL"), gettext=gettext
    )
    return {
        "hub_shell": {
            "logo_compact": param("hub_shell", "HUB_SHELL_LOGO_COMPACT"),
            "footer_year": shell.copyright_years(
                param("hub_shell", "HUB_SHELL_FOOTER_YEAR")
            ),
            "footer_credits": localized(param("hub_shell", "HUB_SHELL_FOOTER_CREDITS")),
            "repository": source,
            "release": shell.release(get_app_version(), source, gettext=gettext),
            "brand_css": shell.brand_css,
            "slot_beyond_menus": shell.slot_beyond_menus,
        }
    }

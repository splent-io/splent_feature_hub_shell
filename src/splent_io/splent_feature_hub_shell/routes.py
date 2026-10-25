from flask import render_template
from splent_io.splent_feature_hub_shell import hub_shell_bp


@hub_shell_bp.route("/hub_shell", methods=["GET"])
def index():
    return render_template("hub_shell/index.html")

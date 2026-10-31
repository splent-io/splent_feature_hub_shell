"""The years of the footer's copyright (shell.copyright_years)."""

from datetime import date

from splent_io.splent_feature_hub_shell.shell import copyright_years

TODAY = date(2026, 10, 31)


def test_a_past_year_runs_to_this_one():
    assert copyright_years("2025", TODAY) == "2025–2026"


def test_this_year_and_a_span_stay_as_they_are():
    assert copyright_years("2026", TODAY) == "2026"
    assert copyright_years("2019-2025", TODAY) == "2019–2025"


def test_nothing_is_nothing():
    assert copyright_years("", TODAY) == ""
    assert copyright_years(None, TODAY) == ""

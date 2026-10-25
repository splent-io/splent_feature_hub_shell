import pytest

from splent_framework.fixtures.fixtures import *  # noqa: F401,F403

PASSWORD = "secret-123456"


@pytest.fixture
def login(test_client):
    """Sign in an active account with no role of its own (auth, which every
    product has, keeps the accounts)."""

    def _login(email="ada@example.com"):
        from splent_io.splent_feature_auth.repositories import UserRepository

        with test_client.application.app_context():
            UserRepository().create(email=email, password=PASSWORD, active=True)
        test_client.post("/login", data={"email": email, "password": PASSWORD})

    return _login

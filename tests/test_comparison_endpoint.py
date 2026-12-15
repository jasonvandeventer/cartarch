"""The CI opt-in must not broaden the comparison command's local boundary."""

import pytest

from scripts.compare_commander_v5 import validate_database_url

CI_URL = "postgresql+psycopg://127.0.0.1:5432/cartarch_test"


@pytest.fixture(autouse=True)
def isolated_endpoint_environment(monkeypatch):
    for key in ("GITHUB_ACTIONS", "CARTARCH_COMPARISON_CI_TEST", "TEST_DATABASE_URL"):
        monkeypatch.delenv(key, raising=False)


@pytest.mark.parametrize("database", ["cartarch_dev", "cartarch_test"])
def test_local_endpoint_needs_no_ci_opt_in(database):
    url = f"postgresql+psycopg://127.0.0.1:55432/{database}"
    assert validate_database_url(url).database == database


def test_ci_endpoint_requires_all_three_explicit_signals(monkeypatch):
    settings = {
        "GITHUB_ACTIONS": "true",
        "CARTARCH_COMPARISON_CI_TEST": "1",
        "TEST_DATABASE_URL": CI_URL,
    }
    for missing in settings:
        for key, value in settings.items():
            monkeypatch.setenv(key, value)
        monkeypatch.delenv(missing)
        with pytest.raises(ValueError, match="Only the isolated"):
            validate_database_url(CI_URL)
    for key, value in settings.items():
        monkeypatch.setenv(key, value)
    assert validate_database_url(CI_URL).port == 5432


@pytest.mark.parametrize(
    "url",
    [
        "postgresql://127.0.0.1:5432/cartarch",
        "postgresql://127.0.0.1:5432/cartarch_dev",
        "postgresql://localhost:5432/cartarch_test",
        "postgresql://remote.example:5432/cartarch_test",
        "postgresql://127.0.0.1:5433/cartarch_test",
        "postgresql://127.0.0.1/cartarch_test",
        "postgresql://127.0.0.1:5432/cartarch_test?host=remote.example",
        "postgresql://127.0.0.1:5432/cartarch_test?options=-csearch_path=public",
        "postgresql://127.0.0.1:55432/cartarch_test?host=remote.example",
        "sqlite:///cartarch_test",
    ],
)
def test_ci_opt_in_cannot_authorize_unsafe_endpoint(monkeypatch, url):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("CARTARCH_COMPARISON_CI_TEST", "1")
    monkeypatch.setenv("TEST_DATABASE_URL", url)
    with pytest.raises(ValueError, match="Only the isolated") as exc:
        validate_database_url(url)
    assert url not in str(exc.value)


@pytest.mark.parametrize(
    "configured",
    ["", "invalid", CI_URL + "?host=elsewhere", CI_URL.replace("127.0.0.1", "localhost")],
)
def test_ci_endpoint_must_match_configured_test_url(monkeypatch, configured):
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    monkeypatch.setenv("CARTARCH_COMPARISON_CI_TEST", "1")
    monkeypatch.setenv("TEST_DATABASE_URL", configured)
    with pytest.raises(ValueError, match="Only the isolated"):
        validate_database_url(CI_URL)

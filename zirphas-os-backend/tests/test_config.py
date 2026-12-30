"""Startup configuration must refuse unsafe values instead of running with them."""

import pytest
from pydantic import ValidationError

from app.core.config import Settings

STRONG_KEY = "config-test-key-with-more-than-thirty-two-characters"


def build(**overrides):
    values = {"database_url": "sqlite://", "secret_key": STRONG_KEY, **overrides}
    return Settings(_env_file=None, **values)


@pytest.mark.parametrize(
    "secret",
    [
        "short-key",
        " " * 40,
        "  abc" + " " * 30,
    ],
)
def test_rejects_short_or_blank_secret_key(secret):
    with pytest.raises(ValidationError):
        build(secret_key=secret)


def test_secret_key_is_hidden_from_repr():
    settings = build()
    assert STRONG_KEY not in repr(settings)


@pytest.mark.parametrize(
    "url",
    [
        "ftp://example.com",
        "javascript:alert(1)",
        "example.com",
        "/relative/path",
        "https://user:pass@example.com",
        "https://example.com/?next=https://evil.example",
        "https://example.com/#fragment",
    ],
)
def test_rejects_unsafe_public_base_url(url):
    with pytest.raises(ValidationError):
        build(public_base_url=url)


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        ("https://os.example.com/", "https://os.example.com"),
        ("http://localhost:8000", "http://localhost:8000"),
        ("https://example.com/app/", "https://example.com/app"),
    ],
)
def test_accepts_absolute_http_urls_without_trailing_slash(url, expected):
    assert build(public_base_url=url).public_base_url == expected


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("access_token_expire_minutes", 0),
        ("access_token_expire_minutes", 1441),
        ("max_upload_bytes", 1023),
        ("max_upload_bytes", 25 * 1024 * 1024 + 1),
        ("login_max_failures", 0),
        ("login_window_seconds", 0),
    ],
)
def test_rejects_out_of_range_limits(field, value):
    with pytest.raises(ValidationError):
        build(**{field: value})


def test_missing_secret_key_has_no_fallback(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(ValidationError):
        Settings(_env_file=None, database_url="sqlite://")

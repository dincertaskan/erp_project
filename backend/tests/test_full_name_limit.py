"""Kullanıcı ve müşteri kartındaki ad soyad aynı üst sınırı paylaşır."""

import pytest

from app.schemas.common import FULL_NAME_MAX_LENGTH
from tests.conftest import auth_headers

TOO_LONG = "a" * (FULL_NAME_MAX_LENGTH + 1)
LONGEST = "a" * FULL_NAME_MAX_LENGTH


def register(client, full_name):
    return client.post(
        "/auth/register", json={"full_name": full_name, "email": "uzun@example.com", "password": "Guclu1234"}
    )


def update_profile(client, user, full_name):
    return client.patch("/auth/me", headers=auth_headers(user), json={"full_name": full_name})


def create_customer(client, user, full_name):
    return client.post(
        "/customers", headers=auth_headers(user), json={"full_name": full_name, "email": "kart@example.com"}
    )


def test_full_name_limit_is_100():
    assert FULL_NAME_MAX_LENGTH == 100


@pytest.fixture
def calls(client, admin, customer):
    return {
        "register": lambda name: register(client, name),
        "profile": lambda name: update_profile(client, customer, name),
        "customer": lambda name: create_customer(client, admin, name),
    }


@pytest.mark.parametrize("endpoint", ["register", "profile", "customer"])
def test_full_name_over_limit_is_rejected(calls, endpoint):
    response = calls[endpoint](TOO_LONG)

    assert response.status_code == 422
    body = response.json()
    assert body["code"] == "VALIDATION_ERROR"
    assert [detail["field"] for detail in body["details"]] == ["full_name"]


@pytest.mark.parametrize("endpoint", ["register", "profile", "customer"])
def test_full_name_at_limit_is_accepted(calls, endpoint):
    assert calls[endpoint](LONGEST).status_code in (200, 201)

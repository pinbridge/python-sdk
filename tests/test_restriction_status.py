"""Analytics of an account Pinterest hid or suspended (API 1.129.0): the answers carry
``restriction_status`` and come from stored history, with unstored metrics as ``None``."""

from __future__ import annotations

import httpx
from _payloads import UUID1, UUID4

from pinbridge_sdk import PinbridgeClient


def _stored(restriction_status: str | None) -> dict:
    return {
        "account_id": UUID4,
        "start_date": "2026-12-01",
        "end_date": "2026-12-25",
        "provider_mode": "pinterest",
        "totals": {"impression": 40, "video_start": None},
        "daily": [{"date": "2026-12-01", "metrics": {"impression": 40, "video_start": None}}],
        "source": "stored",
        "data_as_of": "2026-12-09T02:00:00Z",
        "history_start": "2026-06-27",
        "restriction_status": restriction_status,
    }


def _handler(request: httpx.Request) -> httpx.Response:
    path = request.url.path
    if path == f"/v1/pinterest/accounts/{UUID4}/analytics":
        return httpx.Response(200, json=_stored("hidden"))
    if path == f"/v1/pins/{UUID1}/analytics":
        return httpx.Response(200, json={**_stored("suspended"), "pin_id": UUID1})
    if path == f"/v1/pinterest/accounts/{UUID1}/analytics":
        body = _stored(None)
        del body["restriction_status"]
        return httpx.Response(200, json={**body, "account_id": UUID1})
    raise AssertionError(f"Unexpected request: {request.method} {path}")


def _client() -> PinbridgeClient:
    return PinbridgeClient(
        base_url="https://api.pinbridge.test", transport=httpx.MockTransport(_handler)
    )


def test_analytics_carry_the_restriction_status() -> None:
    with _client() as client:
        account = client.pinterest.account_analytics(UUID4)
        assert account.restriction_status == "hidden"
        assert account.source == "stored"
        assert account.data_as_of is not None
        assert account.totals == {"impression": 40, "video_start": None}

        pin = client.pins.analytics(UUID1)
        assert pin.restriction_status == "suspended"


def test_restriction_status_is_none_when_the_api_does_not_send_it() -> None:
    with _client() as client:
        assert client.pinterest.account_analytics(UUID1).restriction_status is None

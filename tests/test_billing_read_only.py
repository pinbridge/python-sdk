"""The SDK only reads billing. Plans and payments are managed in the web app."""

from __future__ import annotations

import httpx
import pytest
from _payloads import billing_status_response

import pinbridge_sdk
from pinbridge_sdk import AsyncPinbridgeClient, PinbridgeClient
from pinbridge_sdk import models as sdk_models
from pinbridge_sdk.resources import AsyncBillingResource, BillingResource

REMOVED_METHODS = ("checkout", "portal", "pricing")
REMOVED_MODELS = (
    "CheckoutRequest",
    "CheckoutResponse",
    "PortalResponse",
    "PricingAmountResponse",
    "PricingCatalogResponse",
    "PricingPlanResponse",
)


@pytest.mark.parametrize("resource_cls", [BillingResource, AsyncBillingResource])
@pytest.mark.parametrize("name", REMOVED_METHODS)
def test_billing_resource_has_no_web_app_methods(resource_cls: type, name: str) -> None:
    assert not hasattr(resource_cls, name)


@pytest.mark.parametrize("name", REMOVED_MODELS)
def test_web_app_billing_models_are_not_exported(name: str) -> None:
    assert not hasattr(sdk_models, name)
    assert not hasattr(pinbridge_sdk, name)
    assert name not in sdk_models.__all__


def _handler(request: httpx.Request) -> httpx.Response:
    if (request.method, request.url.path) == ("GET", "/v1/billing/status"):
        return httpx.Response(200, json=billing_status_response())
    raise AssertionError(f"Unexpected request: {request.method} {request.url.path}")


def test_sync_billing_status_still_works() -> None:
    transport = httpx.MockTransport(_handler)
    with PinbridgeClient(base_url="https://api.pinbridge.test", transport=transport) as client:
        status = client.billing.status()

    assert status.calls_used == 10
    assert status.quota_calls_monthly > 0


async def test_async_billing_status_still_works() -> None:
    transport = httpx.MockTransport(_handler)
    async with AsyncPinbridgeClient(
        base_url="https://api.pinbridge.test", transport=transport
    ) as client:
        status = await client.billing.status()

    assert status.calls_used == 10
    assert status.quota_calls_monthly > 0

"""Billing status and rate meter resources.

The API and the SDK only read billing. Plans, payment details and invoices are managed on the
Billing page of the PinBridge web app.
"""

from __future__ import annotations

from uuid import UUID

from ..models.billing import BillingStatusResponse
from ..models.system import RateMeterResponse
from .base import AsyncAPIResource, SyncAPIResource


class BillingResource(SyncAPIResource):
    def status(self) -> BillingStatusResponse:
        response = self._request("GET", "/v1/billing/status")
        return self._model(BillingStatusResponse, response)


class RateMeterResource(SyncAPIResource):
    def get(self, account_id: UUID | str) -> RateMeterResponse:
        response = self._request("GET", "/v1/rate-meter", params={"account_id": str(account_id)})
        return self._model(RateMeterResponse, response)


class AsyncBillingResource(AsyncAPIResource):
    async def status(self) -> BillingStatusResponse:
        response = await self._request("GET", "/v1/billing/status")
        return self._model(BillingStatusResponse, response)


class AsyncRateMeterResource(AsyncAPIResource):
    async def get(self, account_id: UUID | str) -> RateMeterResponse:
        response = await self._request(
            "GET",
            "/v1/rate-meter",
            params={"account_id": str(account_id)},
        )
        return self._model(RateMeterResponse, response)

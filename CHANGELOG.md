# Changelog

## 1.14.1 (2026-12-26)

### Added

- `AccountAnalyticsResponse.restriction_status` and `PinAnalyticsResponse.restriction_status`:
  `"hidden"` or `"suspended"` when Pinterest has restricted the account, `None` otherwise (API
  1.129.0 and later). For
  such an account the analytics always come from PinBridge's stored history, whatever `source`
  asks for, and stop at `data_as_of`. A metric that is not stored is `None`.

### Changed

- A change in the API, not in the SDK: since API 1.129.0, creating or renaming a board with a
  name the account already uses is answered with 409 `board_name_taken` where it was a 422. The
  SDK therefore raises `APIError` where it raised `ValidationError`. The error message names the
  existing board when it was found.

## 1.14.0 (2026-12-24)

### Breaking changes

- `client.billing.checkout()`, `client.billing.portal()` and `client.billing.pricing()` are
  removed from the sync and the async client. They called endpoints that only the PinBridge web
  app uses. Plans, payment details and invoices are managed on the Billing page of the
  [web app](https://app.pinbridge.io).
- The models that only those methods used are removed too: `CheckoutRequest`,
  `CheckoutResponse`, `PortalResponse`, `PricingCatalogResponse`, `PricingPlanResponse` and
  `PricingAmountResponse`.
- The SDK no longer reads the plan catalog (the prices and limits of other plans).
  `client.billing.status()` covers only the workspace's own plan. Plans are compared and changed
  on the Billing page of the web app.

### Unchanged

- `client.billing.status()` still returns the plan, the quota and storage use
  (`GET /v1/billing/status`), and `client.rate_meter.get()` still works as before.

Earlier versions are listed on the [GitHub tags page](https://github.com/pinbridge/python-sdk/tags).

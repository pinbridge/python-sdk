"""Pin and job models."""

from __future__ import annotations

from datetime import date, datetime, timezone
from enum import Enum
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import Field, HttpUrl, StringConstraints, field_validator, model_validator

from .base import PinbridgeModel
from .common import ImportJobStatus, ImportSourceType, PinMediaType, PinStatus

PinTitle = Annotated[str, StringConstraints(max_length=100)]
PinDescription = Annotated[str, StringConstraints(max_length=800)]
PinAltText = Annotated[str, StringConstraints(max_length=500)]
IdempotencyKey = Annotated[str, StringConstraints(max_length=255)]
TemplateVersion = Annotated[int, Field(ge=1)]

# Sort orders accepted by ``GET /v1/pins`` (API 1.34.0+).
PinSort = Literal[
    "created_at_desc",
    "created_at_asc",
    "published_at_desc",
    "published_at_asc",
    "title_asc",
    "title_desc",
    "status_asc",
    "status_desc",
]


def _check_template_media(model: Any) -> bool:
    """Check ``template_inputs``; True when the image is drawn from a template.

    Shared by :class:`PinCreate` and ``ScheduleCreate``, as in the API. With
    ``template_inputs`` the template is the image source, so ``image_url`` and
    ``asset_id`` must be left out.
    """
    if model.template_inputs is None:
        return False
    if model.template_id is None:
        raise ValueError("template_inputs needs template_id")
    if model.image_url is not None or model.asset_id is not None:
        raise ValueError(
            "Provide template_inputs or an image (image_url or asset_id), not both: "
            "with template_inputs PinBridge draws the image"
        )
    return True


class PinCreate(PinbridgeModel):
    """A pin to publish (``POST /v1/pins``).

    The image comes from exactly one of ``image_url``, ``asset_id`` or
    ``template_inputs``. With ``template_id`` and ``template_inputs``, PinBridge draws
    the image from the template at the size it was built at (API 1.77.0+).
    ``template_version`` picks a version other than the current one. ``template_id``
    next to an ``image_url`` or ``asset_id`` only records which template the image
    was made with.
    """

    account_id: UUID
    board_id: str
    title: PinTitle
    description: PinDescription | None = None
    alt_text: PinAltText | None = None
    dominant_color: str | None = None
    cover_image_url: HttpUrl | None = None
    cover_image_asset_id: UUID | None = None
    link_url: HttpUrl | None = None
    image_url: HttpUrl | None = None
    asset_id: UUID | None = None
    idempotency_key: IdempotencyKey
    # A gallery template or one of the workspace's (``client.templates.list()``).
    template_id: UUID | None = None
    # Defaults to the template's current version, or the version the gallery shows.
    template_version: TemplateVersion | None = None
    # Values by input name; ``client.templates.get(id).inputs`` lists the inputs and their
    # limits. A photo input takes an image URL, {"src": url, "focus": [x, y], "zoom": 1 to 3,
    # "flip": true}, or {"asset_id": id} with the same options.
    template_inputs: dict[str, Any] | None = None

    @model_validator(mode="after")
    def validate_media_source(self) -> PinCreate:
        drawn = _check_template_media(self)
        if not drawn and self.image_url is None and self.asset_id is None:
            raise ValueError("Either image_url, asset_id or template_inputs must be provided")
        if self.image_url is not None and self.asset_id is not None:
            raise ValueError("Provide either image_url or asset_id, not both")
        if self.cover_image_url is not None and self.cover_image_asset_id is not None:
            raise ValueError("Provide either cover_image_url or cover_image_asset_id, not both")
        if self.template_version is not None and self.template_id is None:
            raise ValueError("template_version needs template_id")
        return self

    @field_validator("dominant_color")
    @classmethod
    def validate_dominant_color(cls, value: str | None) -> str | None:
        if value is None:
            return None
        normalized = value.strip()
        if not normalized:
            return None
        if not normalized.startswith("#"):
            normalized = f"#{normalized}"
        if len(normalized) != 7 or any(
            char not in "0123456789ABCDEFabcdef" for char in normalized[1:]
        ):
            raise ValueError("dominant_color must be a 6-digit hex color (for example #6E7874)")
        return normalized.upper()

    @field_validator("link_url")
    @classmethod
    def validate_link_url_length(cls, value: HttpUrl | None) -> HttpUrl | None:
        if value is None:
            return None
        if len(str(value)) > 2048:
            raise ValueError("link_url must be <= 2048 characters")
        return value

    @field_validator("cover_image_url")
    @classmethod
    def validate_cover_image_url_length(cls, value: HttpUrl | None) -> HttpUrl | None:
        if value is None:
            return None
        if len(str(value)) > 2048:
            raise ValueError("cover_image_url must be <= 2048 characters")
        return value


class PinImportCreate(PinCreate):
    run_at: datetime | None = None

    @field_validator("run_at")
    @classmethod
    def validate_run_at_timezone(cls, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(
                "run_at must include a timezone offset (for example 2026-03-06T10:00:00Z)"
            )
        return value.astimezone(timezone.utc)

    @model_validator(mode="after")
    def refuse_template_inputs(self) -> PinImportCreate:
        # The API does not draw imported pins from templates yet.
        if self.template_inputs is not None:
            raise ValueError(
                "template_inputs can't be imported yet: create these pins one at a time "
                "with POST /v1/pins or POST /v1/schedules"
            )
        return self


class PinUpdate(PinbridgeModel):
    """Partial edit of a pin (``PATCH /v1/pins/{id}``); unset fields are unchanged.

    Only pins that have not published (queued, deferred, failed) can be edited.
    Pinterest's API does not let PinBridge edit a published pin, so the API answers
    ``409`` and the SDK raises :class:`APIError` with ``code == "pin_already_published"``.
    Delete the pin and publish a corrected one instead.
    """

    title: PinTitle | None = None
    description: PinDescription | None = None
    link_url: HttpUrl | None = None
    alt_text: PinAltText | None = None
    board_id: str | None = None

    @field_validator("link_url")
    @classmethod
    def validate_link_url_length(cls, value: HttpUrl | None) -> HttpUrl | None:
        if value is not None and len(str(value)) > 2048:
            raise ValueError("link_url must be <= 2048 characters")
        return value


class PinDeleteResponse(PinbridgeModel):
    """Outcome of ``DELETE /v1/pins/{id}?delete_from_pinterest=true``."""

    id: UUID
    deleted: bool = True
    removed_from_pinterest: bool
    pinterest_pin_id: str | None = None
    reason: str | None = None


class PinBatchItemStatus(str, Enum):
    CREATED = "created"
    EXISTING = "existing"
    FAILED = "failed"


class PinBatchItemResult(PinbridgeModel):
    index: int
    idempotency_key: str
    status: PinBatchItemStatus
    pin: PinResponse | None = None
    error: dict[str, Any] | None = None


class PinBatchResponse(PinbridgeModel):
    created_count: int
    existing_count: int
    failed_count: int
    results: list[PinBatchItemResult] = Field(default_factory=list)
    headroom: dict[str, Any] | None = None


class PinValidationCheckStatus(str, Enum):
    PASSED = "passed"
    FAILED = "failed"
    WARNING = "warning"
    SKIPPED = "skipped"


class PinValidationCheck(PinbridgeModel):
    name: str
    status: PinValidationCheckStatus
    code: str | None = None
    message: str
    remediation: str | None = None
    details: dict[str, Any] | None = None


class PinValidationResponse(PinbridgeModel):
    """Dry-run result of ``POST /v1/pins/validate`` or ``POST /v1/schedules/validate``."""

    valid: bool
    dry_run: bool = True
    checks: list[PinValidationCheck] = Field(default_factory=list)
    resolved: dict[str, Any] | None = None
    existing_pin_id: UUID | None = None
    headroom: dict[str, Any] | None = None


# Where an analytics read is answered from (API 1.33.0+): auto picks PinBridge's
# stored history when it covers the range, stored forces it (up to 366 days),
# live always asks Pinterest (up to 90 days).
AnalyticsSource = Literal["auto", "stored", "live"]


class AnalyticsProviderMode(str, Enum):
    PINTEREST = "pinterest"
    SIMULATED = "simulated"


class AnalyticsDailyMetric(PinbridgeModel):
    date: date
    data_status: str | None = None
    metrics: dict[str, Any] = Field(default_factory=dict)


class PinAnalyticsResponse(PinbridgeModel):
    pin_id: UUID
    pinterest_pin_id: str | None = None
    account_id: UUID
    start_date: date
    end_date: date
    provider_mode: AnalyticsProviderMode
    # Each metric summed over the range; total_comments / total_reactions are lifetime.
    totals: dict[str, Any] = Field(default_factory=dict)
    daily: list[AnalyticsDailyMetric] = Field(default_factory=list)
    # live | stored | simulated (API 1.33.0+).
    source: str | None = None
    data_as_of: datetime | None = None
    history_start: date | None = None
    # Set when the pin no longer exists on Pinterest (API 1.35.0+).
    removed_from_pinterest_at: datetime | None = None
    # "hidden" or "suspended" when Pinterest restricted the pin's account (API 1.129.0+):
    # the figures then always come from stored history and stop at data_as_of.
    restriction_status: str | None = None


class PinRetryRequest(PinbridgeModel):
    """Optional overrides when retrying a failed pin."""

    board_id: str | None = None
    account_id: UUID | None = None


class PinResponse(PinbridgeModel):
    id: UUID
    workspace_id: UUID
    pinterest_account_id: UUID
    status: PinStatus
    media_type: PinMediaType
    title: str
    description: str | None = None
    # Deprecated: None for pins created from API 1.65.1 on. Kept for code that reads it.
    related_terms: list[str] | None = None
    alt_text: str | None = None
    dominant_color: str | None = None
    cover_image_url: str | None = None
    link_url: str | None = None
    media_url: str
    image_url: str
    asset_id: UUID | None = None
    board_id: str
    # The pin template the image was drawn with, and the version used (API 1.70.0+).
    template_id: UUID | None = None
    template_version: int | None = None
    pinterest_pin_id: str | None = None
    error_code: str | None = None
    error_message: str | None = None
    idempotency_key: str
    created_at: datetime
    updated_at: datetime
    published_at: datetime | None = None
    # When the pin last failed (API 1.35.0+).
    failed_at: datetime | None = None
    # When PinBridge found the published pin deleted on Pinterest; status stays
    # ``published`` (API 1.35.0+).
    removed_from_pinterest_at: datetime | None = None


class JobStatusResponse(PinbridgeModel):
    job_id: UUID
    pin_id: UUID
    status: PinStatus
    submitted_at: datetime
    completed_at: datetime | None = None
    pinterest_pin_id: str | None = None
    error_code: str | None = None
    error_message: str | None = None


class BulkPinImportRowResult(PinbridgeModel):
    row_number: int
    status: str
    pin_id: UUID | None = None
    schedule_id: UUID | None = None
    idempotency_key: str | None = None
    error_code: str | None = None
    error_message: str | None = None


class ImportJobResponse(PinbridgeModel):
    id: UUID
    workspace_id: UUID
    source_type: ImportSourceType
    status: ImportJobStatus
    source_filename: str | None = None
    total_rows: int
    processed_rows: int
    created_rows: int
    existing_rows: int
    failed_rows: int
    results: list[BulkPinImportRowResult] = Field(default_factory=list)
    error_message: str | None = None
    started_at: datetime | None = None
    completed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime


PinBatchItemResult.model_rebuild()
PinBatchResponse.model_rebuild()

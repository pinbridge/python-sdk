"""Shared enums and error schema models."""

from __future__ import annotations

from enum import Enum

from .base import PinbridgeModel


class Plan(str, Enum):
    FREE = "free"
    EXPLORER = "explorer"
    STARTER = "starter"
    GROWTH = "growth"
    PRO = "pro"
    ENTERPRISE = "enterprise"


class BillingStatus(str, Enum):
    ACTIVE = "active"
    TRIALING = "trialing"
    PAST_DUE = "past_due"
    CANCELED = "canceled"
    UNPAID = "unpaid"


class BillingCycle(str, Enum):
    MONTHLY = "monthly"
    ANNUAL = "annual"


class WorkspaceEnvironment(str, Enum):
    PRODUCTION = "production"
    SANDBOX = "sandbox"


class PinStatus(str, Enum):
    QUEUED = "queued"
    DEFERRED = "deferred"
    PUBLISHING = "publishing"
    PUBLISHED = "published"
    FAILED = "failed"


class PinMediaType(str, Enum):
    IMAGE = "image"
    VIDEO = "video"


class ImportSourceType(str, Enum):
    JSON = "json"
    CSV = "csv"


class ImportJobStatus(str, Enum):
    QUEUED = "queued"
    PROCESSING = "processing"
    COMPLETED = "completed"
    COMPLETED_WITH_ERRORS = "completed_with_errors"
    FAILED = "failed"


class ScheduleStatus(str, Enum):
    SCHEDULED = "scheduled"
    QUEUED = "queued"
    DEFERRED = "deferred"
    RUNNING = "running"
    DONE = "done"
    FAILED = "failed"
    CANCELED = "canceled"


class ValidationErrorItem(PinbridgeModel):
    loc: list[str | int]
    msg: str
    type: str


class HTTPValidationError(PinbridgeModel):
    detail: list[ValidationErrorItem]

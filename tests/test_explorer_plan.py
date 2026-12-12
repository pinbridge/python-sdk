"""Explorer plan deserializes on every model and endpoint that uses Plan."""

from __future__ import annotations

import json

import httpx
from _payloads import (
    UUID4,
    auth_response,
    billing_status_response,
    me_response,
    pricing_catalog_response,
    project_switch_response,
    projects_context_response,
)

from pinbridge_sdk import PinbridgeClient
from pinbridge_sdk.models import (
    AuthResponse,
    BillingCycle,
    BillingStatusResponse,
    CheckoutRequest,
    LoginRequest,
    MeResponse,
    Plan,
    PricingCatalogResponse,
    ProjectResponse,
    ProjectsContextResponse,
    ProjectSwitchResponse,
    RegisterRequest,
    SwitchProjectRequest,
)


def test_plan_explorer_member() -> None:
    assert Plan.EXPLORER == "explorer"
    assert Plan.EXPLORER.value == "explorer"
    assert Plan("explorer") is Plan.EXPLORER
    assert [member.value for member in Plan] == [
        "free",
        "explorer",
        "starter",
        "growth",
        "pro",
        "enterprise",
    ]


def test_billing_models_deserialize_explorer() -> None:
    status_payload = billing_status_response()
    status_payload["plan"] = "explorer"
    status = BillingStatusResponse.model_validate(status_payload)
    assert status.plan is Plan.EXPLORER

    catalog_payload = pricing_catalog_response()
    catalog_payload["plans"][0]["plan"] = "explorer"
    catalog = PricingCatalogResponse.model_validate(catalog_payload)
    assert catalog.plans[0].plan is Plan.EXPLORER

    checkout = CheckoutRequest.model_validate({"plan": "explorer", "billing_cycle": "monthly"})
    assert checkout.plan is Plan.EXPLORER
    assert checkout.model_dump(mode="json")["plan"] == "explorer"
    assert (
        CheckoutRequest(plan=Plan.EXPLORER, billing_cycle=BillingCycle.ANNUAL).plan is Plan.EXPLORER
    )


def test_auth_and_project_models_deserialize_explorer() -> None:
    auth_payload = auth_response()
    auth_payload["workspace"]["plan"] = "explorer"
    auth = AuthResponse.model_validate(auth_payload)
    assert auth.workspace.plan is Plan.EXPLORER
    assert auth.active_project.plan is Plan.EXPLORER
    assert auth.projects[0].plan is Plan.EXPLORER

    me_payload = me_response()
    me_payload["workspace"]["plan"] = "explorer"
    me = MeResponse.model_validate(me_payload)
    assert me.workspace.plan is Plan.EXPLORER
    assert me.active_project.plan is Plan.EXPLORER

    projects_payload = projects_context_response()
    projects_payload["active_project"]["plan"] = "explorer"
    for project in projects_payload["projects"]:
        project["plan"] = "explorer"
    context = ProjectsContextResponse.model_validate(projects_payload)
    assert context.active_project.plan is Plan.EXPLORER
    assert {project.plan for project in context.projects} == {Plan.EXPLORER}
    assert ProjectResponse.model_validate(projects_payload["projects"][1]).plan is Plan.EXPLORER

    switch_payload = project_switch_response()
    switch_payload["active_project"]["plan"] = "explorer"
    for project in switch_payload["projects"]:
        project["plan"] = "explorer"
    switched = ProjectSwitchResponse.model_validate(switch_payload)
    assert switched.active_project.plan is Plan.EXPLORER
    assert {project.plan for project in switched.projects} == {Plan.EXPLORER}


def test_plan_endpoints_deserialize_explorer() -> None:
    status_payload = billing_status_response()
    status_payload["plan"] = "explorer"
    catalog_payload = pricing_catalog_response()
    catalog_payload["plans"][0]["plan"] = "explorer"
    auth_payload = auth_response()
    auth_payload["workspace"]["plan"] = "explorer"
    me_payload = me_response()
    me_payload["workspace"]["plan"] = "explorer"
    projects_payload = projects_context_response()
    projects_payload["active_project"]["plan"] = "explorer"
    for project in projects_payload["projects"]:
        project["plan"] = "explorer"
    switch_payload = project_switch_response()
    switch_payload["active_project"]["plan"] = "explorer"
    for project in switch_payload["projects"]:
        project["plan"] = "explorer"

    checkout_body: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        path = request.url.path
        if request.method == "GET" and path == "/v1/billing/status":
            return httpx.Response(200, json=status_payload)
        if request.method == "GET" and path == "/v1/billing/pricing":
            return httpx.Response(200, json=catalog_payload)
        if request.method == "POST" and path == "/v1/billing/checkout":
            checkout_body.update(json.loads(request.content))
            return httpx.Response(200, json={"url": "https://checkout.stripe.test"})
        if request.method == "POST" and path == "/v1/auth/register":
            return httpx.Response(201, json=auth_payload)
        if request.method == "POST" and path == "/v1/auth/login":
            return httpx.Response(200, json=auth_payload)
        if request.method == "GET" and path == "/v1/auth/me":
            return httpx.Response(200, json=me_payload)
        if request.method == "GET" and path == "/v1/projects":
            return httpx.Response(200, json=projects_payload)
        if request.method == "POST" and path == "/v1/projects/sandbox":
            return httpx.Response(201, json=projects_payload)
        if request.method == "POST" and path == "/v1/projects/switch":
            return httpx.Response(200, json=switch_payload)
        raise AssertionError(f"Unexpected request: {request.method} {path}")

    transport = httpx.MockTransport(handler)
    with PinbridgeClient(base_url="https://api.pinbridge.test", transport=transport) as client:
        assert client.billing.status().plan is Plan.EXPLORER
        assert client.billing.pricing().plans[0].plan is Plan.EXPLORER
        client.billing.checkout(
            CheckoutRequest(plan=Plan.EXPLORER, billing_cycle=BillingCycle.MONTHLY)
        )
        registered = client.auth.register(
            RegisterRequest(
                full_name="SDK User",
                email="dev@pinbridge.io",
                password="secret123",
            )
        )
        logged_in = client.auth.login(LoginRequest(email="dev@pinbridge.io", password="secret123"))
        me = client.auth.me()
        projects = client.projects.list()
        sandbox = client.projects.create_sandbox()
        switched = client.projects.switch(SwitchProjectRequest(project_id=UUID4))

    assert checkout_body["plan"] == "explorer"
    assert registered.workspace.plan is Plan.EXPLORER
    assert logged_in.active_project.plan is Plan.EXPLORER
    assert me.workspace.plan is Plan.EXPLORER
    assert projects.active_project.plan is Plan.EXPLORER
    assert {project.plan for project in projects.projects} == {Plan.EXPLORER}
    assert sandbox.active_project.plan is Plan.EXPLORER
    assert switched.active_project.plan is Plan.EXPLORER
    assert {project.plan for project in switched.projects} == {Plan.EXPLORER}

import asyncio
import json
from datetime import date

import httpx
import pytest

from app.services.asaas import (
    AsaasClient,
    AsaasConfigError,
    AsaasError,
    AsaasNotConfigured,
)

SECRET = "chave-de-teste-que-nao-pode-vazar"


def make_client(handler, **kwargs):
    kwargs.setdefault("api_key", SECRET)
    kwargs.setdefault("environment", "sandbox")
    return AsaasClient(transport=httpx.MockTransport(handler), **kwargs)


def test_sandbox_base_url_and_key_only_in_header():
    seen = {}

    def handler(request):
        seen["url"] = str(request.url)
        seen["token"] = request.headers.get("access_token")
        return httpx.Response(200, json={"data": []})

    client = make_client(handler)
    status = asyncio.run(client.check_connection())
    assert status["configured"] is True
    assert status["environment"] == "sandbox"
    assert status["authenticated"] is True
    assert seen["url"].startswith("https://api-sandbox.asaas.com/v3/customers")
    assert seen["token"] == SECRET
    assert SECRET not in json.dumps(status)


def test_production_only_when_explicit():
    urls = []

    def handler(request):
        urls.append(str(request.url))
        return httpx.Response(200, json={"data": []})

    client = make_client(handler, environment="production")
    asyncio.run(client.check_connection())
    assert urls[0].startswith("https://api.asaas.com/v3/")


def test_without_key_billing_is_off_with_clear_error():
    client = AsaasClient(api_key="", environment="sandbox")
    status = asyncio.run(client.check_connection())
    assert status["configured"] is False
    assert status["authenticated"] is False
    with pytest.raises(AsaasNotConfigured):
        asyncio.run(client.get_subscription("sub_1"))


def test_wrong_environment_never_falls_back_to_production():
    client = AsaasClient(api_key=SECRET, environment="prod")
    status = asyncio.run(client.check_connection())
    assert status["configured"] is False
    assert status["authenticated"] is False
    with pytest.raises(AsaasConfigError):
        asyncio.run(client.get_subscription("sub_1"))


def test_provider_error_does_not_leak_key():
    def handler(request):
        return httpx.Response(
            400,
            json={
                "errors": [
                    {"code": "invalid", "description": "Cliente inválido."}
                ]
            },
        )

    client = make_client(handler)
    with pytest.raises(AsaasError) as exc:
        asyncio.run(client.get_payment("pay_1"))
    assert "400" in str(exc.value)
    assert "Cliente inválido." in str(exc.value)
    assert SECRET not in str(exc.value)


def test_ensure_customer_reuses_existing_reference():
    calls = []

    def handler(request):
        calls.append((request.method, request.url.path))
        return httpx.Response(
            200, json={"data": [{"id": "cus_1", "name": "Empresa"}]}
        )

    client = make_client(handler)
    customer = asyncio.run(
        client.ensure_customer(
            name="Empresa",
            email="financeiro@empresa.example",
            cpf_cnpj="12345678000190",
            external_reference="org-1",
        )
    )
    assert customer["id"] == "cus_1"
    assert calls == [("GET", "/v3/customers")]


def test_create_subscription_sends_value_and_reference():
    bodies = []

    def handler(request):
        if request.method == "GET":
            return httpx.Response(200, json={"data": []})
        bodies.append(json.loads(request.content))
        return httpx.Response(200, json={"id": "sub_1", "status": "ACTIVE"})

    client = make_client(handler)
    subscription = asyncio.run(
        client.create_subscription(
            customer_id="cus_1",
            value_cents=14900,
            next_due_date=date(2027, 1, 15),
            external_reference="org-1-piloto",
            description="LeiaNota Piloto",
        )
    )
    assert subscription["id"] == "sub_1"
    assert bodies[0]["value"] == 149.0
    assert bodies[0]["cycle"] == "MONTHLY"
    assert bodies[0]["externalReference"] == "org-1-piloto"
    assert SECRET not in json.dumps(bodies)


def test_cancel_and_read_operations_hit_expected_paths():
    calls = []

    def handler(request):
        calls.append((request.method, request.url.path))
        return httpx.Response(200, json={"id": "sub_1", "deleted": True})

    client = make_client(handler)
    asyncio.run(client.get_subscription("sub_1"))
    asyncio.run(client.cancel_subscription("sub_1"))
    asyncio.run(client.list_subscription_payments("sub_1"))
    assert calls == [
        ("GET", "/v3/subscriptions/sub_1"),
        ("DELETE", "/v3/subscriptions/sub_1"),
        ("GET", "/v3/subscriptions/sub_1/payments"),
    ]

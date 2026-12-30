"""Asaas billing client (sandbox first, production only when explicit).

The client is deliberately inert until configured: without
``ASAAS_API_KEY`` every operation raises :class:`AsaasNotConfigured`
with a clear message and the rest of the product keeps working. The
base URL follows ``ASAAS_ENV`` — ``sandbox`` (default) talks to the
test environment and ``production`` is only reached when that exact
value is configured; any other value is a configuration error, never
a silent fallback to production.

The API key is sent only in the ``access_token`` header and is never
included in logs, exception messages or return values. Provider
errors are reduced to the HTTP status and the provider's own error
descriptions, which do not contain the key.

Idempotency: Asaas does not accept an idempotency-key header, so
creation calls carry an ``externalReference`` and are preceded by a
lookup for that reference. Retrying a creation with the same
reference returns the existing record instead of duplicating it.
"""

import logging
from datetime import date
from decimal import Decimal

import httpx

from app.core.config import Settings, settings

logger = logging.getLogger(__name__)

_BASE_URLS = {
    "sandbox": "https://api-sandbox.asaas.com/v3",
    "production": "https://api.asaas.com/v3",
}


class AsaasError(Exception):
    """Provider or transport failure, without secrets in the message."""


class AsaasNotConfigured(AsaasError):
    """Billing provider is off: no API key configured."""


class AsaasConfigError(AsaasError):
    """Billing provider environment is not sandbox/production."""


class AsaasClient:
    def __init__(
        self,
        *,
        api_key: str = "",
        environment: str = "sandbox",
        timeout_seconds: float = 15.0,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._api_key = api_key.strip()
        self.environment = environment.strip().lower()
        self._timeout = timeout_seconds
        self._transport = transport

    @classmethod
    def from_settings(cls, config: Settings = settings) -> "AsaasClient":
        return cls(
            api_key=config.ASAAS_API_KEY.get_secret_value(),
            environment=config.ASAAS_ENV,
            timeout_seconds=config.ASAAS_TIMEOUT_SECONDS,
        )

    @property
    def configured(self) -> bool:
        return bool(self._api_key) and self.environment in _BASE_URLS

    @property
    def base_url(self) -> str:
        try:
            return _BASE_URLS[self.environment]
        except KeyError:
            raise AsaasConfigError(
                "ASAAS_ENV deve ser 'sandbox' ou 'production'."
            ) from None

    def _require_configured(self) -> None:
        if self.environment not in _BASE_URLS:
            raise AsaasConfigError(
                "ASAAS_ENV deve ser 'sandbox' ou 'production'."
            )
        if not self._api_key:
            raise AsaasNotConfigured(
                "Cobrança não configurada: ASAAS_API_KEY ausente."
            )

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: dict | None = None,
        payload: dict | None = None,
    ) -> dict:
        self._require_configured()
        headers = {
            "access_token": self._api_key,
            "Content-Type": "application/json",
            "User-Agent": "LeiaNota",
        }
        try:
            async with httpx.AsyncClient(
                base_url=self.base_url,
                headers=headers,
                timeout=self._timeout,
                transport=self._transport,
            ) as client:
                response = await client.request(
                    method, path, params=params, json=payload
                )
        except httpx.HTTPError as exc:
            # Transport errors may embed the request; keep only the type.
            logger.warning("Asaas request failed: %s", type(exc).__name__)
            raise AsaasError(
                "Falha de comunicação com o provedor de cobrança."
            ) from None
        if response.status_code >= 400:
            descriptions = []
            try:
                body = response.json()
            except ValueError:
                body = {}
            for error in body.get("errors", []) if isinstance(body, dict) else []:
                if isinstance(error, dict) and error.get("description"):
                    descriptions.append(str(error["description"]))
            detail = "; ".join(descriptions) or "erro do provedor"
            logger.warning(
                "Asaas %s %s -> %s", method, path, response.status_code
            )
            raise AsaasError(
                f"Provedor de cobrança recusou a operação "
                f"({response.status_code}): {detail}"
            )
        if not response.content:
            return {}
        try:
            data = response.json()
        except ValueError:
            raise AsaasError(
                "Resposta inválida do provedor de cobrança."
            ) from None
        return data if isinstance(data, dict) else {"data": data}

    async def check_connection(self) -> dict:
        """Read-only proof the key works; creates nothing at the provider."""
        if self.environment not in _BASE_URLS:
            return {
                "provider": "asaas",
                "configured": False,
                "environment": self.environment or None,
                "authenticated": False,
                "detail": "ASAAS_ENV deve ser 'sandbox' ou 'production'.",
            }
        if not self._api_key:
            return {
                "provider": "asaas",
                "configured": False,
                "environment": self.environment,
                "authenticated": False,
                "detail": "ASAAS_API_KEY ausente; cobrança desligada.",
            }
        try:
            await self._request("GET", "/customers", params={"limit": 1})
        except AsaasError as exc:
            return {
                "provider": "asaas",
                "configured": True,
                "environment": self.environment,
                "authenticated": False,
                "detail": str(exc),
            }
        return {
            "provider": "asaas",
            "configured": True,
            "environment": self.environment,
            "authenticated": True,
            "detail": "Chave aceita pelo provedor; nenhuma cobrança criada.",
        }

    async def find_customer_by_reference(self, external_reference: str) -> dict | None:
        data = await self._request(
            "GET",
            "/customers",
            params={"externalReference": external_reference, "limit": 1},
        )
        items = data.get("data") or []
        return items[0] if items else None

    async def ensure_customer(
        self,
        *,
        name: str,
        email: str,
        cpf_cnpj: str,
        external_reference: str,
    ) -> dict:
        existing = await self.find_customer_by_reference(external_reference)
        if existing:
            return existing
        return await self._request(
            "POST",
            "/customers",
            payload={
                "name": name,
                "email": email,
                "cpfCnpj": cpf_cnpj,
                "externalReference": external_reference,
                "notificationDisabled": True,
            },
        )

    async def find_subscription_by_reference(
        self, external_reference: str
    ) -> dict | None:
        data = await self._request(
            "GET",
            "/subscriptions",
            params={"externalReference": external_reference, "limit": 1},
        )
        items = data.get("data") or []
        return items[0] if items else None

    async def create_subscription(
        self,
        *,
        customer_id: str,
        value_cents: int,
        next_due_date: date,
        external_reference: str,
        description: str,
        billing_type: str = "UNDEFINED",
        cycle: str = "MONTHLY",
    ) -> dict:
        existing = await self.find_subscription_by_reference(external_reference)
        if existing:
            return existing
        return await self._request(
            "POST",
            "/subscriptions",
            payload={
                "customer": customer_id,
                "billingType": billing_type,
                "value": float(Decimal(value_cents) / Decimal(100)),
                "nextDueDate": next_due_date.isoformat(),
                "cycle": cycle,
                "description": description,
                "externalReference": external_reference,
            },
        )

    async def get_subscription(self, subscription_id: str) -> dict:
        return await self._request("GET", f"/subscriptions/{subscription_id}")

    async def cancel_subscription(self, subscription_id: str) -> dict:
        return await self._request("DELETE", f"/subscriptions/{subscription_id}")

    async def get_payment(self, payment_id: str) -> dict:
        return await self._request("GET", f"/payments/{payment_id}")

    async def list_subscription_payments(self, subscription_id: str) -> dict:
        return await self._request(
            "GET", f"/subscriptions/{subscription_id}/payments"
        )

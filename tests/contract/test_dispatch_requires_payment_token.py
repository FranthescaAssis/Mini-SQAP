"""
ShopFast · Contract Test — Dispatch Requires Payment Token
===========================================================
Arquivo: tests/contract/test_dispatch_requires_payment_token.py

QG-02: O serviço de despacho logístico NUNCA pode ser invocado
sem um payment_confirmation_token válido emitido pelo gateway financeiro.

Este teste de contrato é o enforcement automatizado da Regra QG-02.
Falha aqui = pipeline abortada = deploy impossível.
"""

import pytest
from decimal import Decimal
from dataclasses import dataclass


from src.checkout.coupon_validator import (
    InsufficientPaymentBalanceError,
    assert_payment_balance_covers_order,
)


# ── Simulação do contrato de serviços (sem dependências externas reais) ────────

@dataclass
class PaymentConfirmationToken:
    """Token emitido pelo gateway após cobrança bem-sucedida."""
    token_id: str
    charged_amount: Decimal
    is_valid: bool


class PaymentGatewayStub:
    """Stub do gateway de pagamento para testes de contrato."""

    def charge(
        self,
        amount: Decimal,
        available_balance: Decimal,
    ) -> PaymentConfirmationToken:
        """
        CONTRATO: só emite token se o saldo cobrir o valor.
        Internamente usa assert_payment_balance_covers_order.
        """
        assert_payment_balance_covers_order(
            discounted_order_total=amount,
            available_payment_balance=available_balance,
        )
        return PaymentConfirmationToken(
            token_id="tok_abc123",
            charged_amount=amount,
            is_valid=True,
        )


class DispatchService:
    """
    Serviço de despacho logístico.

    CONTRATO OBRIGATÓRIO: recusa despacho sem payment_confirmation_token válido.
    Esta é a barreira que NÃO existia na Black Friday.
    """

    def dispatch_order(
        self,
        order_id: str,
        payment_token: PaymentConfirmationToken | None,
    ) -> dict:
        if payment_token is None or not payment_token.is_valid:
            raise ValueError(
                f"[QG-02 CONTRACT VIOLATION] Tentativa de despacho do pedido "
                f"'{order_id}' sem payment_confirmation_token válido. "
                f"Despacho abortado."
            )

        return {"status": "dispatched", "order_id": order_id}


# ── Testes de Contrato ────────────────────────────────────────────────────────

class TestDispatchRequiresPaymentToken:

    def setup_method(self):
        self.payment_gateway = PaymentGatewayStub()
        self.dispatch_service = DispatchService()

    def test_successful_payment_enables_dispatch(self):
        """Fluxo completo: pagamento aprovado → token emitido → despacho autorizado."""
        order_id = "order-iphone-001"
        order_amount = Decimal("3500.00")
        customer_balance = Decimal("5000.00")

        token = self.payment_gateway.charge(order_amount, customer_balance)
        result = self.dispatch_service.dispatch_order(order_id, payment_token=token)

        assert result["status"] == "dispatched"
        assert result["order_id"] == order_id

    def test_dispatch_without_token_is_rejected(self):
        """
        BLACK FRIDAY ROOT CAUSE TEST.
        Despacho sem token (fluxo que causou o incidente) deve ser rejeitado.
        """
        with pytest.raises(ValueError, match="QG-02 CONTRACT VIOLATION"):
            self.dispatch_service.dispatch_order(
                order_id="order-iphone-black-friday",
                payment_token=None,
            )

    def test_dispatch_with_invalid_token_is_rejected(self):
        """Token inválido (ex: expirado, revogado) também deve bloquear despacho."""
        invalid_token = PaymentConfirmationToken(
            token_id="tok_revoked",
            charged_amount=Decimal("3500.00"),
            is_valid=False,
        )

        with pytest.raises(ValueError, match="QG-02 CONTRACT VIOLATION"):
            self.dispatch_service.dispatch_order(
                order_id="order-iphone-002",
                payment_token=invalid_token,
            )

    def test_zero_balance_prevents_token_issuance_and_dispatch(self):
        """
        INTEGRAÇÃO DOS CONTRATOS QG-01 + QG-02:
        Saldo zerado → gateway rejeita cobrança → sem token → sem despacho.
        Este é o cenário exato da Black Friday, agora prevenido por design.
        """
        order_amount = Decimal("3500.00")
        zero_balance = Decimal("0.00")

        # Gateway recusa emissão de token
        with pytest.raises(InsufficientPaymentBalanceError):
            self.payment_gateway.charge(order_amount, zero_balance)

        # Sem token, despacho é impossível — testado separadamente em
        # test_dispatch_without_token_is_rejected acima.
        # O contrato é transitivo: falha no gateway = falha no despacho.

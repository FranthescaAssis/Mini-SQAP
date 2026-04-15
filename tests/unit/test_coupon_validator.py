"""
ShopFast · Unit Tests — Coupon Validator
=========================================
Arquivo: tests/unit/test_coupon_validator.py

Cobertura exigida pelo QG-01: 95% dos caminhos críticos de pagamento.
Cada teste representa um cenário de negócio real e nomeado (Ubiquitous Language).
"""

import pytest
from decimal import Decimal


from src.checkout.coupon_validator import (
    Coupon,
    CouponRejectionReason,
    InsufficientPaymentBalanceError,
    assert_payment_balance_covers_order,
    calculate_discounted_order_total,
    validate_coupon_for_order,
)


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture
def black_friday_coupon() -> Coupon:
    """Cupom BLACK50: 50% de desconto, pedido mínimo R$100."""
    return Coupon(
        code="BLACK50",
        discount_percentage=Decimal("0.50"),
        minimum_order_amount=Decimal("100.00"),
        is_active=True,
    )


@pytest.fixture
def expired_coupon() -> Coupon:
    return Coupon(
        code="EXPIRED10",
        discount_percentage=Decimal("0.10"),
        minimum_order_amount=Decimal("50.00"),
        is_active=False,
    )


# ── Testes: validate_coupon_for_order ─────────────────────────────────────────

class TestCouponValidation:

    def test_valid_coupon_returns_correct_discount(self, black_friday_coupon):
        order_total = Decimal("2000.00")  # iPhone price range

        result = validate_coupon_for_order(black_friday_coupon, order_total)

        assert result.is_valid is True
        assert result.discount_amount == Decimal("1000.00")
        assert result.rejection_reason is None

    def test_none_coupon_is_rejected_as_not_found(self):
        result = validate_coupon_for_order(coupon=None, order_total=Decimal("500.00"))

        assert result.is_valid is False
        assert result.rejection_reason == CouponRejectionReason.COUPON_NOT_FOUND
        assert result.discount_amount == Decimal("0")

    def test_expired_coupon_is_rejected(self, expired_coupon):
        result = validate_coupon_for_order(expired_coupon, order_total=Decimal("200.00"))

        assert result.is_valid is False
        assert result.rejection_reason == CouponRejectionReason.COUPON_EXPIRED

    def test_order_below_minimum_amount_is_rejected(self, black_friday_coupon):
        order_below_minimum = Decimal("99.99")

        result = validate_coupon_for_order(black_friday_coupon, order_below_minimum)

        assert result.is_valid is False
        assert result.rejection_reason == CouponRejectionReason.ORDER_BELOW_MINIMUM

    def test_order_exactly_at_minimum_is_accepted(self, black_friday_coupon):
        result = validate_coupon_for_order(
            black_friday_coupon,
            order_total=Decimal("100.00"),
        )
        assert result.is_valid is True


# ── Testes: calculate_discounted_order_total ──────────────────────────────────

class TestDiscountCalculation:

    def test_fifty_percent_discount_on_iphone_price(self, black_friday_coupon):
        iphone_price = Decimal("7000.00")

        discounted_total = calculate_discounted_order_total(iphone_price, black_friday_coupon)

        assert discounted_total == Decimal("3500.00")

    def test_discount_does_not_mutate_original_order_total(self, black_friday_coupon):
        original_total = Decimal("500.00")

        calculate_discounted_order_total(original_total, black_friday_coupon)

        assert original_total == Decimal("500.00")  # Imutabilidade garantida


# ── Testes: assert_payment_balance_covers_order ───────────────────────────────
# Este é o teste que NÃO EXISTIA na Black Friday e causou o incidente.

class TestPaymentBalanceAssertion:

    def test_sufficient_balance_does_not_raise(self):
        """Caminho feliz: saldo cobre o pedido."""
        assert_payment_balance_covers_order(
            discounted_order_total=Decimal("3500.00"),
            available_payment_balance=Decimal("5000.00"),
        )  # Não deve levantar exceção

    def test_zero_balance_raises_insufficient_balance_error(self):
        """
        THE BLACK FRIDAY SCENARIO.
        Cartão com saldo zerado tentando comprar iPhone com 50% off.
        Este teste, se existisse, teria bloqueado o deploy via QG-01.
        """
        with pytest.raises(InsufficientPaymentBalanceError) as exc_info:
            assert_payment_balance_covers_order(
                discounted_order_total=Decimal("3500.00"),
                available_payment_balance=Decimal("0.00"),
            )

        assert exc_info.value.required == Decimal("3500.00")
        assert exc_info.value.available == Decimal("0.00")

    def test_balance_one_cent_below_required_raises_error(self):
        """Boundary test: saldo R$0,01 abaixo do necessário deve ser rejeitado."""
        with pytest.raises(InsufficientPaymentBalanceError):
            assert_payment_balance_covers_order(
                discounted_order_total=Decimal("3500.00"),
                available_payment_balance=Decimal("3499.99"),
            )

    def test_balance_exactly_equal_to_order_is_accepted(self):
        """Boundary test: saldo exatamente igual ao pedido deve ser aceito."""
        assert_payment_balance_covers_order(
            discounted_order_total=Decimal("3500.00"),
            available_payment_balance=Decimal("3500.00"),
        )  # Não deve levantar exceção

    def test_error_message_contains_both_amounts(self):
        """A mensagem de erro deve expor os valores para debugging em logs."""
        with pytest.raises(InsufficientPaymentBalanceError) as exc_info:
            assert_payment_balance_covers_order(
                discounted_order_total=Decimal("1000.00"),
                available_payment_balance=Decimal("200.00"),
            )

        error_message = str(exc_info.value)
        assert "1000.00" in error_message
        assert "200.00" in error_message

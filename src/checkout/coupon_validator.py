"""
ShopFast · Coupon Validator
===========================
Módulo: src/checkout/coupon_validator.py
Responsabilidade única: validar elegibilidade de um cupom para um pedido.

Clean Code aplicado:
- SRP (Single Responsibility Principle): este módulo não despacha, não cobra, não exibe UI.
- Nomes reveladores de intenção (Clean Code cap. 2): sem abreviações, sem nomes genéricos.
- Funções pequenas com um único nível de abstração (Clean Code cap. 3).
- Sem efeitos colaterais: funções puras retornam resultado, não alteram estado externo.
- Exceções tipadas substituem códigos de erro implícitos (Clean Code cap. 7).
"""

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum, auto


# ── Tipos de domínio ──────────────────────────────────────────────────────────

class CouponRejectionReason(Enum):
    COUPON_NOT_FOUND       = auto()
    COUPON_EXPIRED         = auto()
    INSUFFICIENT_BALANCE   = auto()   # ← THE reason the Black Friday incident happened
    ORDER_BELOW_MINIMUM    = auto()


@dataclass(frozen=True)
class Coupon:
    code: str
    discount_percentage: Decimal   # ex: Decimal("0.50") para 50%
    minimum_order_amount: Decimal
    is_active: bool


@dataclass(frozen=True)
class CouponValidationResult:
    is_valid: bool
    discount_amount: Decimal
    rejection_reason: CouponRejectionReason | None = None


# ── Exceções de domínio ───────────────────────────────────────────────────────

class InsufficientPaymentBalanceError(Exception):
    """
    Levantada quando o saldo disponível no gateway de pagamento
    não cobre o valor final do pedido após aplicação do desconto.

    Esta exceção deve SEMPRE ser capturada pelo serviço de pedidos
    ANTES de qualquer chamada ao serviço de despacho logístico.
    """
    def __init__(self, required: Decimal, available: Decimal):
        self.required = required
        self.available = available
        super().__init__(
            f"Saldo insuficiente: necessário R${required:.2f}, "
            f"disponível R${available:.2f}."
        )


# ── Lógica de validação (funções puras, sem efeito colateral) ─────────────────

def calculate_discounted_order_total(
    order_total: Decimal,
    coupon: Coupon,
) -> Decimal:
    """Retorna o valor final do pedido após aplicar o desconto do cupom."""
    discount_amount = order_total * coupon.discount_percentage
    return order_total - discount_amount


def validate_coupon_for_order(
    coupon: Coupon | None,
    order_total: Decimal,
) -> CouponValidationResult:
    """
    Valida se um cupom pode ser aplicado a um pedido.

    Não realiza cobrança, não acessa banco de dados, não despacha.
    Retorna um resultado imutável que o serviço de pedidos deve
    interpretar ANTES de prosseguir com pagamento ou despacho.
    """
    if coupon is None:
        return CouponValidationResult(
            is_valid=False,
            discount_amount=Decimal("0"),
            rejection_reason=CouponRejectionReason.COUPON_NOT_FOUND,
        )

    if not coupon.is_active:
        return CouponValidationResult(
            is_valid=False,
            discount_amount=Decimal("0"),
            rejection_reason=CouponRejectionReason.COUPON_EXPIRED,
        )

    if order_total < coupon.minimum_order_amount:
        return CouponValidationResult(
            is_valid=False,
            discount_amount=Decimal("0"),
            rejection_reason=CouponRejectionReason.ORDER_BELOW_MINIMUM,
        )

    discount_amount = order_total * coupon.discount_percentage

    return CouponValidationResult(
        is_valid=True,
        discount_amount=discount_amount,
    )


def assert_payment_balance_covers_order(
    discounted_order_total: Decimal,
    available_payment_balance: Decimal,
) -> None:
    """
    Garante que o saldo no gateway de pagamento cobre o pedido após desconto.

    CONTRATO: deve ser invocado OBRIGATORIAMENTE entre a validação do cupom
    e a chamada ao serviço de despacho logístico. Se esta função não levantar
    exceção, a cobrança pode prosseguir com segurança.

    Raises:
        InsufficientPaymentBalanceError: se o saldo for insuficiente.
            O serviço de pedidos DEVE capturar esta exceção e abortar
            o fluxo antes de qualquer despacho.
    """
    if available_payment_balance < discounted_order_total:
        raise InsufficientPaymentBalanceError(
            required=discounted_order_total,
            available=available_payment_balance,
        )

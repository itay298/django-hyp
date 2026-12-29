from decimal import Decimal, InvalidOperation
from urllib.parse import urlencode
from django.conf import settings
from django.shortcuts import redirect
from django.views import View

from .client import HypClient
from .conf import HypConfig
from .exceptions import HypConnectionError
from .models import HypTransaction
from .signals import hyp_payment_failed, hyp_payment_succeeded


def _parse_decimal(raw_value: str) -> Decimal:
    try:
        return Decimal(raw_value)
    except (InvalidOperation, TypeError):
        return Decimal('0.00')


def _get_or_create_transaction(order_id: str, tenant_id: str, amount: Decimal) -> HypTransaction:
    transaction = (
        HypTransaction.objects.filter(order_id=order_id, tenant_id=tenant_id)
        .order_by('-created_at')
        .first()
    )
    if transaction is None:
        transaction = HypTransaction.objects.create(
            order_id=order_id,
            tenant_id=tenant_id,
            amount=amount,
        )
    return transaction


class BaseHypCallbackView(View):
    def get_hyp_config(self, request) -> HypConfig:
        """
        במערכת Multi-Tenant SaaS ניתן לרשת מחלקה זו ולשלוף את פרטי המסוף של הדייר
        (למשל לפי request.tenant או לפי Fild1 ב-request.GET).
        """
        return HypConfig.from_settings()

    def get_success_url(self, transaction: HypTransaction) -> str:
        base_url = getattr(settings, 'HYP_SUCCESS_REDIRECT_URL', '/payment/success/')
        return f'{base_url}?{urlencode({"order_id": transaction.order_id})}'

    def get_error_url(self, transaction: HypTransaction, reason: str = '') -> str:
        base_url = getattr(settings, 'HYP_ERROR_REDIRECT_URL', '/payment/error/')
        return f'{base_url}?{urlencode({"order_id": transaction.order_id, "reason": reason})}'


class HypSuccessCallbackView(BaseHypCallbackView):
    def get(self, request, *args, **kwargs):
        order_id = request.GET.get('Order', '')
        tenant_id = request.GET.get('Fild1', '')
        amount = _parse_decimal(request.GET.get('Amount', '0.00'))
        ccode = request.GET.get('CCode', '')

        transaction = _get_or_create_transaction(order_id, tenant_id, amount)
        transaction.hyp_transaction_id = request.GET.get('Id', '')
        transaction.approval_number = request.GET.get('ACode', '')
        transaction.last4_digits = request.GET.get('L4digit', '')[:4]
        transaction.ccode = ccode

        client = HypClient(config=self.get_hyp_config(request))
        try:
            is_verified = client.verify_callback(request.GET)
        except HypConnectionError:
            is_verified = False

        if is_verified and ccode == '0':
            transaction.status = HypTransaction.Status.PAID
            transaction.save()
            hyp_payment_succeeded.send(
                sender=self.__class__,
                transaction=transaction,
                query_params=request.GET,
                request=request,
            )
            return redirect(self.get_success_url(transaction))

        transaction.status = HypTransaction.Status.FAILED
        transaction.save()
        reason = 'verification_failed' if not is_verified else f'ccode_{ccode}'
        hyp_payment_failed.send(
            sender=self.__class__,
            transaction=transaction,
            query_params=request.GET,
            request=request,
            reason=reason,
        )
        return redirect(self.get_error_url(transaction, reason=reason))


class HypErrorCallbackView(BaseHypCallbackView):
    def get(self, request, *args, **kwargs):
        order_id = request.GET.get('Order', '')
        tenant_id = request.GET.get('Fild1', '')
        amount = _parse_decimal(request.GET.get('Amount', '0.00'))
        ccode = request.GET.get('CCode', 'error')

        transaction = _get_or_create_transaction(order_id, tenant_id, amount)
        transaction.status = HypTransaction.Status.FAILED
        transaction.ccode = ccode
        transaction.save()

        reason = f'ccode_{ccode}'
        hyp_payment_failed.send(
            sender=self.__class__,
            transaction=transaction,
            query_params=request.GET,
            request=request,
            reason=reason,
        )
        return redirect(self.get_error_url(transaction, reason=reason))

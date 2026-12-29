from django.dispatch import Signal

# שולח: transaction, query_params, request
hyp_payment_succeeded = Signal()

# שולח: transaction, query_params, request, reason
hyp_payment_failed = Signal()

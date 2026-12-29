from django.contrib import admin
from .models import HypTransaction


@admin.register(HypTransaction)
class HypTransactionAdmin(admin.ModelAdmin):
    list_display = (
        'order_id',
        'tenant_id',
        'amount',
        'status',
        'hyp_transaction_id',
        'approval_number',
        'last4_digits',
        'ccode',
        'created_at',
    )
    list_filter = ('status', 'tenant_id', 'created_at')
    search_fields = ('order_id', 'hyp_transaction_id', 'approval_number')
    readonly_fields = (
        'tenant_id',
        'order_id',
        'amount',
        'hyp_transaction_id',
        'approval_number',
        'last4_digits',
        'ccode',
        'created_at',
        'updated_at',
    )

from django.db import models


class HypTransaction(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        PAID = 'paid', 'Paid'
        FAILED = 'failed', 'Failed'

    tenant_id = models.CharField(max_length=128, blank=True, db_index=True)
    order_id = models.CharField(max_length=128, db_index=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(
        max_length=20,
        choices=Status.choices,
        default=Status.PENDING,
    )

    # נתוני אישור מותרים לשמירה בלבד (תואם PCI DSS - ללא PAN/CVV/Expiry)
    hyp_transaction_id = models.CharField(max_length=128, blank=True)  # Id
    approval_number = models.CharField(max_length=64, blank=True)      # ACode
    last4_digits = models.CharField(max_length=4, blank=True)          # L4digit
    ccode = models.CharField(max_length=16, blank=True)                # CCode

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f'Order {self.order_id} ({self.status} - {self.amount})'

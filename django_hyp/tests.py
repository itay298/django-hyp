from decimal import Decimal
from unittest.mock import MagicMock, patch
from django.test import TestCase
from django.urls import reverse

from .client import HypClient
from .conf import HypConfig
from .exceptions import HypSignatureError
from .models import HypTransaction
from .signals import hyp_payment_failed, hyp_payment_succeeded


class HypClientTests(TestCase):
    def setUp(self):
        self.config = HypConfig(
            terminal_number='0010131918',
            api_key='TEST_KEY',
            passp='TEST_PASSP',
            api_url='https://pay.hyp.co.il/p/',
        )
        self.client_api = HypClient(config=self.config)

    @patch('django_hyp.client.requests.get')
    def test_create_payment_url_success(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.text = 'action=pay&Amount=149.90&Order=ORD-1&signature=ABC123'
        mock_resp.raise_for_status.return_value = None
        mock_get.return_value = mock_resp

        url = self.client_api.create_payment_url(
            order_id='ORD-1',
            amount=Decimal('149.90'),
            info='Demo Order ORD-1',
            email='buyer@example.com',
            phone='0501234567',
        )

        self.assertTrue(url.startswith('https://pay.hyp.co.il/p/?'))
        self.assertIn('signature=ABC123', url)

    @patch('django_hyp.client.requests.get')
    def test_create_payment_url_raises_on_hyp_error(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.text = 'CCode=901'
        mock_resp.raise_for_status.return_value = None
        mock_get.return_value = mock_resp

        with self.assertRaises(HypSignatureError):
            self.client_api.create_payment_url(
                order_id='ORD-2',
                amount=Decimal('50.00'),
                info='Broken Order',
            )

    @patch('django_hyp.client.requests.get')
    def test_verify_callback_preserves_parameter_order(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.text = 'CCode=0'
        mock_resp.raise_for_status.return_value = None
        mock_get.return_value = mock_resp

        incoming = {'Id': '999', 'CCode': '0', 'Order': 'ORD-1', 'Sign': 'SIG123'}
        result = self.client_api.verify_callback(incoming)

        self.assertTrue(result)
        called_params = mock_get.call_args.kwargs['params']
        self.assertEqual(
            called_params,
            [
                ('action', 'APISign'),
                ('What', 'VERIFY'),
                ('Masof', '0010131918'),
                ('KEY', 'TEST_KEY'),
                ('PassP', 'TEST_PASSP'),
                ('Id', '999'),
                ('CCode', '0'),
                ('Order', 'ORD-1'),
                ('Sign', 'SIG123'),
            ],
        )


class HypCallbackViewTests(TestCase):
    @patch('django_hyp.client.requests.get')
    def test_success_callback_updates_transaction_and_fires_signal(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.text = 'CCode=0'
        mock_resp.raise_for_status.return_value = None
        mock_get.return_value = mock_resp

        received = []

        def receiver(sender, transaction, **kwargs):
            received.append(transaction.order_id)

        hyp_payment_succeeded.connect(receiver)
        try:
            url = reverse('django_hyp:callback_success')
            response = self.client.get(
                url,
                {
                    'Id': '555444',
                    'CCode': '0',
                    'Amount': '199.00',
                    'ACode': '0012345',
                    'Order': 'ORD-77',
                    'L4digit': '4580',
                    'Fild1': 'tenant_alpha',
                    'Sign': 'VALID_SIG',
                },
            )
        finally:
            hyp_payment_succeeded.disconnect(receiver)

        self.assertEqual(response.status_code, 302)
        tx = HypTransaction.objects.get(order_id='ORD-77')
        self.assertEqual(tx.status, HypTransaction.Status.PAID)
        self.assertEqual(tx.tenant_id, 'tenant_alpha')
        self.assertEqual(tx.last4_digits, '4580')
        self.assertEqual(received, ['ORD-77'])

    @patch('django_hyp.client.requests.get')
    def test_tampered_callback_marks_failed_and_fires_failed_signal(self, mock_get):
        mock_resp = MagicMock()
        mock_resp.text = 'CCode=902'
        mock_resp.raise_for_status.return_value = None
        mock_get.return_value = mock_resp

        failures = []

        def receiver(sender, transaction, reason, **kwargs):
            failures.append((transaction.order_id, reason))

        hyp_payment_failed.connect(receiver)
        try:
            url = reverse('django_hyp:callback_success')
            response = self.client.get(
                url,
                {
                    'Id': '555445',
                    'CCode': '0',
                    'Amount': '1.00',
                    'Order': 'ORD-TAMPERED',
                    'Fild1': 'tenant_alpha',
                    'Sign': 'FAKE_SIG',
                },
            )
        finally:
            hyp_payment_failed.disconnect(receiver)

        self.assertEqual(response.status_code, 302)
        tx = HypTransaction.objects.get(order_id='ORD-TAMPERED')
        self.assertEqual(tx.status, HypTransaction.Status.FAILED)
        self.assertEqual(failures, [('ORD-TAMPERED', 'verification_failed')])

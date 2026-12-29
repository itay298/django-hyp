import logging
from decimal import Decimal
from typing import Mapping, Optional
import requests

from .conf import HypConfig
from .exceptions import HypConnectionError, HypSignatureError

logger = logging.getLogger(__name__)


class HypClient:
    def __init__(self, config: Optional[HypConfig] = None):
        self.config = config or HypConfig.from_settings()

    def create_payment_url(
        self,
        *,
        order_id: str,
        amount: Decimal | float | str,
        info: str,
        email: str = '',
        phone: str = '',
        coin: str = '1',
        lang: str = 'HEB',
        installments: int = 1,
        extra_params: Optional[dict] = None,
    ) -> str:
        """
        שולח בקשת APISign (SIGN) ל-HYP ומחזיר קישור חתום להפניית הלקוח.
        """
        params = {
            'action': 'APISign',
            'What': 'SIGN',
            'Sign': 'True',
            'Masof': self.config.terminal_number,
            'KEY': self.config.api_key,
            'PassP': self.config.passp,
            'Amount': f'{Decimal(str(amount)):.2f}',
            'Coin': coin,
            'Order': str(order_id),
            'Info': info,
            'PageLang': lang,
            'UTF8': 'True',
            'email': email,
            'cell': phone,
            'Tash': str(installments),
        }
        if extra_params:
            params.update(extra_params)

        try:
            response = requests.get(
                self.config.api_url,
                params=params,
                timeout=self.config.timeout,
            )
            response.raise_for_status()
            signed_query = response.text.strip()
        except requests.RequestException as exc:
            logger.exception('HYP Connection Failed for order %s', order_id)
            raise HypConnectionError(str(exc)) from exc

        if 'signature=' not in signed_query.lower():
            logger.error('HYP SIGN Error for order %s: %s', order_id, signed_query)
            raise HypSignatureError(f'HYP returned error: {signed_query}')

        return f'{self.config.api_url}?{signed_query}'

    def verify_callback(self, query_params: Mapping[str, str]) -> bool:
        """
        מוודא מול שרתי HYP שהפרמטרים שחזרו ב-Success לא זויפו.
        משתמש ב-list of tuples כדי לשמור על סדר הפרמטרים המחמיר של HYP.
        """
        params = [
            ('action', 'APISign'),
            ('What', 'VERIFY'),
            ('Masof', self.config.terminal_number),
            ('KEY', self.config.api_key),
            ('PassP', self.config.passp),
        ]

        for key, value in query_params.items():
            params.append((key, value))

        try:
            response = requests.get(
                self.config.api_url,
                params=params,
                timeout=self.config.timeout,
            )
            response.raise_for_status()
            response_text = response.text.strip()
        except requests.RequestException as exc:
            logger.exception('HYP Verify Connection Failed')
            raise HypConnectionError(str(exc)) from exc

        if response_text == 'CCode=0':
            return True

        logger.error('HYP Verification Failed. Response: %s', response_text)
        return False

from dataclasses import dataclass
from django.conf import settings


@dataclass(frozen=True)
class HypConfig:
    terminal_number: str
    api_key: str
    passp: str
    api_url: str = 'https://pay.hyp.co.il/p/'
    timeout: int = 10

    @classmethod
    def from_settings(cls) -> 'HypConfig':
        return cls(
            terminal_number=getattr(settings, 'HYP_TERMINAL_NUMBER', ''),
            api_key=getattr(settings, 'HYP_API_KEY', ''),
            passp=getattr(settings, 'HYP_PASSP', ''),
            api_url=getattr(settings, 'HYP_API_URL', 'https://pay.hyp.co.il/p/'),
            timeout=getattr(settings, 'HYP_TIMEOUT', 10),
        )

    @property
    def is_test_terminal(self) -> bool:
        return self.terminal_number.startswith('00100')
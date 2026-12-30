# django-hyp: README + docs

# django-hyp: README

A Django library for HYP (YaadPay) card payments. It works for a single store and for a multi-tenant SaaS setup, where each tenant has its own HYP terminal.

## Features

- `HypClient` to create signed payment links (HYP `APISign` / `SIGN`) and to verify callbacks (HYP `APISign` / `VERIFY`).
- `HypConfig` to keep the terminal settings. Pass one config per tenant, or read them from Django settings.
- `HypTransaction` model to store the order status and the approval data.
- Ready-made callback views for success and error callbacks.
- Signals that fire when a payment succeeds or fails.
- Custom exceptions for network, signature and verification errors.
- A Django admin page for `HypTransaction`.

## Requirements

- Python 3.10 or newer
- Django 4.2 or newer
- requests 2.31.0 or newer

## Installation

Install the package directly from GitHub with pip:

```bash
pip install git+https://github.com/itay298/django-hyp.git
```

To pin a version:

```bash
pip install git+https://github.com/itay298/django-hyp.git@v0.1.0
```

To install a local copy in editable mode (for development):

```bash
git clone https://github.com/itay298/django-hyp.git
cd django-hyp
pip install -e .
```

## Quick start

### 1. Add the app

Add `django_hyp` to `INSTALLED_APPS` in your `settings.py`:

```python
INSTALLED_APPS = [
    # ...
    "django_hyp",
]
```

### 2. Add the settings

```python
HYP_TERMINAL_NUMBER = "0010131918"   # your Masof number
HYP_API_KEY = "your_api_key"
HYP_PASSP = "your_passp"

# Optional
HYP_API_URL = "https://pay.hyp.co.il/p/"
HYP_TIMEOUT = 10
HYP_SUCCESS_REDIRECT_URL = "/payment/success/"
HYP_ERROR_REDIRECT_URL = "/payment/error/"
```

### 3. Run the migrations

```bash
python manage.py migrate
```

### 4. Add the callback URLs

In your project `urls.py`:

```python
from django.urls import include, path

urlpatterns = [
    # ...
    path("hyp/", include("django_hyp.urls")),
]
```

This adds these two endpoints:

| URL | Name | View |
| --- | --- | --- |
| `/hyp/callback/success/` | `django_hyp:callback_success` | `HypSuccessCallbackView` |
| `/hyp/callback/error/` | `django_hyp:callback_error` | `HypErrorCallbackView` |

### 5. Create a payment

```python
from decimal import Decimal
from django_hyp import HypClient

client = HypClient()  # reads HYP_* values from settings
payment_url = client.create_payment_url(
    order_id="ORD-1001",
    amount=Decimal("149.90"),
    info="Order ORD-1001",
    email="customer@example.com",
    phone="0501234567",
)
# Redirect the customer to payment_url
```

### 6. Handle the result

Connect to the signals in your app:

```python
from django_hyp.signals import hyp_payment_succeeded, hyp_payment_failed

def on_success(sender, transaction, query_params, request, **kwargs):
    # Mark the order as paid, send a receipt, etc.
    ...

def on_failure(sender, transaction, query_params, request, reason, **kwargs):
    # reason is "verification_failed" or "ccode_<code>"
    ...

hyp_payment_succeeded.connect(on_success)
hyp_payment_failed.connect(on_failure)
```

## Multi-tenant setup

Pass a separate `HypConfig` for each tenant:

```python
from decimal import Decimal
from django_hyp import HypClient, HypConfig

config = HypConfig(
    terminal_number=tenant.hyp_masof,
    api_key=tenant.hyp_api_key,
    passp=tenant.hyp_passp,
)
client = HypClient(config=config)
payment_url = client.create_payment_url(
    order_id="ORD-1001",
    amount=Decimal("149.90"),
    info="Store order ORD-1001",
    email="customer@example.com",
    phone="0501234567",
    extra_params={"Fild1": tenant.id},
)
```

For callbacks, subclass the callback views and override `get_hyp_config(self, request)` to return the config of the right tenant. The tenant ID is read from the `Fild1` parameter.

## Documentation

More details are in the `docs/` folder:

- [Installation](docs/installation.md)
- [Configuration](docs/configuration.md)
- [Usage](docs/usage.md)
- [Multi-tenant setup](docs/multi-tenant.md)
- [API reference](docs/api-reference.md)

## Security and PCI DSS

`HypTransaction` stores only the approval fields that are allowed to be kept: `Id`, `ACode`, `L4digit` and `CCode`. Full card numbers (PAN), expiry dates and CVV are never sent to or stored on your server. HYP hosts the payment page.

Each callback is verified with HYP (`APISign` / `VERIFY`) before the transaction is marked as paid. A callback with a bad signature or a non-zero `CCode` marks the transaction as failed and fires `hyp_payment_failed`.

## License

Add your license here.

---

# docs/installation.md

## Requirements

- Python 3.10 or newer
- Django 4.2 or newer
- requests 2.31.0 or newer

## Install from GitHub with pip

```bash
pip install git+https://github.com/itay298/django-hyp.git
```

To install a specific tag or branch:

```bash
pip install git+https://github.com/itay298/django-hyp.git@v0.1.0
pip install git+https://github.com/itay298/django-hyp.git@main
```

## Install in editable mode (development)

```bash
git clone https://github.com/itay298/django-hyp.git
cd django-hyp
pip install -e .
```

With `uv`:

```bash
uv venv
source .venv/bin/activate
uv pip install -e .
```

## Add the app

In `settings.py`:

```python
INSTALLED_APPS = [
    # ...
    "django_hyp",
]
```

## Run the migrations

```bash
python manage.py migrate
```

The migration creates the `HypTransaction` table.

## Add the URLs

In the project `urls.py`:

```python
from django.urls import include, path

urlpatterns = [
    # ...
    path("hyp/", include("django_hyp.urls")),
]
```

Set the callback URLs of your HYP terminal to point to these endpoints, for example:

- Success: `https://your-domain.com/hyp/callback/success/`
- Error: `https://your-domain.com/hyp/callback/error/`

## Run the tests

```bash
python manage.py test django_hyp
```

---

# docs/configuration.md

You can configure the library in two ways: with Django settings, or with a `HypConfig` object.

## Django settings

`HypConfig.from_settings()` reads these values from `settings.py`:

| Setting | Default | Description |
| --- | --- | --- |
| `HYP_TERMINAL_NUMBER` | `""` | Your HYP Masof number. |
| `HYP_API_KEY` | `""` | Your HYP API key (`KEY`). |
| `HYP_PASSP` | `""` | Your HYP password (`PassP`). |
| `HYP_API_URL` | `"https://pay.hyp.co.il/p/"` | The HYP API endpoint. |
| `HYP_TIMEOUT` | `10` | Timeout in seconds for requests to HYP. |
| `HYP_SUCCESS_REDIRECT_URL` | `"/payment/success/"` | Where the success callback redirects the customer. |
| `HYP_ERROR_REDIRECT_URL` | `"/payment/error/"` | Where the error and failed callbacks redirect the customer. |

Example:

```python
HYP_TERMINAL_NUMBER = "0010131918"
HYP_API_KEY = "your_api_key"
HYP_PASSP = "your_passp"
HYP_TIMEOUT = 15
HYP_SUCCESS_REDIRECT_URL = "/checkout/done/"
HYP_ERROR_REDIRECT_URL = "/checkout/failed/"
```

When you create `HypClient()` with no arguments, it reads the settings above.

## `HypConfig` object

`HypConfig` is a frozen dataclass with these fields:

| Field | Default | Description |
| --- | --- | --- |
| `terminal_number` | required | Your HYP Masof number. |
| `api_key` | required | Your HYP API key. |
| `passp` | required | Your HYP password. |
| `api_url` | `"https://pay.hyp.co.il/p/"` | The HYP API endpoint. |
| `timeout` | `10` | Timeout in seconds for requests to HYP. |

```python
from django_hyp import HypConfig

config = HypConfig(
    terminal_number="0010131918",
    api_key="your_api_key",
    passp="your_passp",
)
```

`config.is_test_terminal` returns `True` when the terminal number starts with `00100`.

## Redirect URLs

After a callback, the customer is redirected to:

- Success: `{HYP_SUCCESS_REDIRECT_URL}?order_id=<order_id>`
- Error: `{HYP_ERROR_REDIRECT_URL}?order_id=<order_id>&reason=<reason>`

The `reason` value is one of:

- `verification_failed`: HYP did not confirm the callback data.
- `ccode_<code>`: HYP returned a payment code other than 0, for example `ccode_4`.

## Exceptions

All exceptions are in `django_hyp.exceptions`:

| Exception | When it is raised |
| --- | --- |
| `HypError` | Base class for all library errors. |
| `HypConnectionError` | The request to HYP failed (network or HTTP error). |
| `HypSignatureError` | `create_payment_url` did not get a signed URL from HYP. |
| `HypVerificationError` | Reserved for a failed verification. `verify_callback` returns `False` instead. |

---

# docs/usage.md

## Create a payment link

```python
from decimal import Decimal
from django_hyp import HypClient

client = HypClient()
payment_url = client.create_payment_url(
    order_id="ORD-1001",
    amount=Decimal("149.90"),
    info="Order ORD-1001",
    email="customer@example.com",
    phone="0501234567",
)
```

`create_payment_url` sends a `SIGN` request to HYP and returns a full URL with the signature. Redirect the customer to this URL to open the HYP payment page.

Arguments:

| Argument | Type | Default | Description |
| --- | --- | --- | --- |
| `order_id` | `str` | required | Your order ID. Sent as `Order`. |
| `amount` | `Decimal`, `float` or `str` | required | The amount to charge. Sent with two decimals. |
| `info` | `str` | required | Text shown to the customer and in HYP reports. Sent as `Info`. |
| `email` | `str` | `""` | Customer email. |
| `phone` | `str` | `""` | Customer phone. Sent as `cell`. |
| `coin` | `str` | `"1"` | Currency code for HYP. `1` is ILS. |
| `lang` | `str` | `"HEB"` | Payment page language. Sent as `PageLang`. |
| `installments` | `int` | `1` | Number of payments. Sent as `Tash`. |
| `extra_params` | `dict` or `None` | `None` | Extra parameters added to the request, for example `{"Fild1": tenant.id}`. |

If HYP does not return a signed URL, `create_payment_url` raises `HypSignatureError`. If the request fails, it raises `HypConnectionError`.

## Callback views

The library includes two views:

- `HypSuccessCallbackView`: verifies the callback data with HYP. When the verification passes and `CCode` is `0`, it marks the transaction as `paid` and fires `hyp_payment_succeeded`. In any other case it marks the transaction as `failed` and fires `hyp_payment_failed`.
- `HypErrorCallbackView`: marks the transaction as `failed` and fires `hyp_payment_failed`.

Both views read these parameters from the callback: `Order`, `Amount`, `CCode`, `Fild1` (tenant ID), `Id`, `ACode` and `L4digit`.

If no transaction exists for the order ID and tenant ID, the view creates one.

## Signals

```python
from django.dispatch import receiver
from django_hyp.signals import hyp_payment_succeeded, hyp_payment_failed

@receiver(hyp_payment_succeeded)
def handle_success(sender, transaction, query_params, request, **kwargs):
    order = Order.objects.get(number=transaction.order_id)
    order.mark_paid()

@receiver(hyp_payment_failed)
def handle_failure(sender, transaction, query_params, request, reason, **kwargs):
    logger.warning("Payment failed for %s: %s", transaction.order_id, reason)
```

Signal arguments:

| Signal | Arguments |
| --- | --- |
| `hyp_payment_succeeded` | `transaction`, `query_params`, `request` |
| `hyp_payment_failed` | `transaction`, `query_params`, `request`, `reason` |

## Verify a callback yourself

```python
from django_hyp import HypClient

client = HypClient()
is_valid = client.verify_callback(request.GET)
```

`verify_callback` sends the callback parameters to HYP with `What=VERIFY` and keeps their order. It returns `True` only when HYP replies with `CCode=0`.

## `HypTransaction` model

| Field | Description |
| --- | --- |
| `tenant_id` | Tenant ID from the `Fild1` parameter. Empty for a single store. |
| `order_id` | Your order ID. |
| `amount` | The amount. |
| `status` | `pending`, `paid` or `failed`. |
| `hyp_transaction_id` | HYP's `Id`. |
| `approval_number` | HYP's `ACode`. |
| `last4_digits` | Last 4 digits of the card (`L4digit`). |
| `ccode` | HYP's `CCode`. |
| `created_at`, `updated_at` | Timestamps. |

The admin page shows these fields and lets you filter and search them.

---

# docs/multi-tenant.md

In a SaaS setup, each tenant has its own HYP terminal: a Masof number, an API key and a password. Pass a `HypConfig` for each tenant instead of using the global settings.

## Create a payment for a tenant

```python
from decimal import Decimal
from django_hyp import HypClient, HypConfig

def create_payment_for_tenant(tenant, order_id, amount, email, phone):
    config = HypConfig(
        terminal_number=tenant.hyp_masof,
        api_key=tenant.hyp_api_key,
        passp=tenant.hyp_passp,
    )
    client = HypClient(config=config)
    return client.create_payment_url(
        order_id=order_id,
        amount=Decimal(str(amount)),
        info=f"Store order {order_id}",
        email=email,
        phone=phone,
        extra_params={"Fild1": tenant.id},
    )
```

`Fild1` is saved as `tenant_id` on the transaction when the callback arrives.

## Callbacks per tenant

Subclass the callback views and override `get_hyp_config(self, request)` to return the config of the right tenant.

```python
# myapp/views.py
from django_hyp.conf import HypConfig
from django_hyp.views import HypSuccessCallbackView, HypErrorCallbackView
from myapp.models import Tenant


class MySuccessCallbackView(HypSuccessCallbackView):
    def get_hyp_config(self, request):
        tenant_id = request.GET.get("Fild1", "")
        tenant = Tenant.objects.filter(pk=tenant_id).first()
        if tenant is None:
            return HypConfig.from_settings()
        return HypConfig(
            terminal_number=tenant.hyp_masof,
            api_key=tenant.hyp_api_key,
            passp=tenant.hyp_passp,
        )


class MyErrorCallbackView(HypErrorCallbackView):
    def get_hyp_config(self, request):
        tenant_id = request.GET.get("Fild1", "")
        tenant = Tenant.objects.filter(pk=tenant_id).first()
        if tenant is None:
            return HypConfig.from_settings()
        return HypConfig(
            terminal_number=tenant.hyp_masof,
            api_key=tenant.hyp_api_key,
            passp=tenant.hyp_passp,
        )
```

Use your own URLs for the callbacks:

```python
from django.urls import path
from myapp.views import MyErrorCallbackView, MySuccessCallbackView

urlpatterns = [
    path("hyp/callback/success/", MySuccessCallbackView.as_view(), name="callback_success"),
    path("hyp/callback/error/", MyErrorCallbackView.as_view(), name="callback_error"),
]
```

You can also override the redirect URLs:

```python
class MySuccessCallbackView(HypSuccessCallbackView):
    def get_success_url(self, transaction):
        return f"https://{transaction.tenant_id}.example.com/orders/{transaction.order_id}/done/"

    def get_error_url(self, transaction, reason=""):
        return f"https://{transaction.tenant_id}.example.com/orders/{transaction.order_id}/failed/"
```

---

# docs/api-reference.md

## `django_hyp.HypClient`

```python
HypClient(config: Optional[HypConfig] = None)
```

When `config` is `None`, the client calls `HypConfig.from_settings()`.

### `create_payment_url(...) -> str`

```python
client.create_payment_url(
    *,
    order_id: str,
    amount: Decimal | float | str,
    info: str,
    email: str = "",
    phone: str = "",
    coin: str = "1",
    lang: str = "HEB",
    installments: int = 1,
    extra_params: Optional[dict] = None,
) -> str
```

Sends `action=APISign&What=SIGN` to HYP with the terminal settings and returns `{api_url}?{signed_query}`.

Raises:

- `HypConnectionError` if the request fails.
- `HypSignatureError` if the response has no `signature` parameter.

### `verify_callback(query_params: Mapping[str, str]) -> bool`

Sends `action=APISign&What=VERIFY` to HYP with the terminal settings and the callback parameters, in their original order. Returns `True` when HYP replies `CCode=0`. Returns `False` for any other reply.

Raises:

- `HypConnectionError` if the request fails.

## `django_hyp.HypConfig`

Frozen dataclass.

| Field | Type | Default |
| --- | --- | --- |
| `terminal_number` | `str` | required |
| `api_key` | `str` | required |
| `passp` | `str` | required |
| `api_url` | `str` | `"https://pay.hyp.co.il/p/"` |
| `timeout` | `int` | `10` |

### `HypConfig.from_settings() -> HypConfig`

Reads `HYP_TERMINAL_NUMBER`, `HYP_API_KEY`, `HYP_PASSP`, `HYP_API_URL` and `HYP_TIMEOUT` from Django settings.

### `is_test_terminal` (property) -> `bool`

Returns `True` when `terminal_number` starts with `00100`.

## Views (`django_hyp.views`)

### `BaseHypCallbackView`

| Method | Description |
| --- | --- |
| `get_hyp_config(request) -> HypConfig` | Returns the config for the request. Override it for multi-tenant setups. Default: `HypConfig.from_settings()`. |
| `get_success_url(transaction) -> str` | Returns the success redirect URL with `?order_id=`. |
| `get_error_url(transaction, reason="") -> str` | Returns the error redirect URL with `?order_id=&reason=`. |

### `HypSuccessCallbackView`

Handles GET callbacks. Reads `Order`, `Fild1`, `Amount`, `CCode`, `Id`, `ACode` and `L4digit`. Verifies the callback with HYP, updates the transaction, sends a signal and redirects.

### `HypErrorCallbackView`

Handles GET callbacks. Reads `Order`, `Fild1`, `Amount` and `CCode`. Marks the transaction as failed, sends `hyp_payment_failed` and redirects.

## URLs (`django_hyp.urls`)

`app_name = "django_hyp"`

| Path | Name |
| --- | --- |
| `callback/success/` | `django_hyp:callback_success` |
| `callback/error/` | `django_hyp:callback_error` |

## Signals (`django_hyp.signals`)

| Signal | Arguments |
| --- | --- |
| `hyp_payment_succeeded` | `sender`, `transaction`, `query_params`, `request` |
| `hyp_payment_failed` | `sender`, `transaction`, `query_params`, `request`, `reason` |

## Exceptions (`django_hyp.exceptions`)

- `HypError`: base class.
- `HypConnectionError(HypError)`
- `HypSignatureError(HypError)`
- `HypVerificationError(HypError)`

## Model (`django_hyp.models.HypTransaction`)

Fields: `tenant_id`, `order_id`, `amount`, `status`, `hyp_transaction_id`, `approval_number`, `last4_digits`, `ccode`, `created_at`, `updated_at`.

`HypTransaction.Status` has three values: `PENDING` (`"pending"`), `PAID` (`"paid"`), `FAILED` (`"failed"`).
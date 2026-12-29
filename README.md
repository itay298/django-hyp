# django-hyp

ספריית Python / Django לאינטגרציית סליקה מול **HYP (YaadPay)** המותאמת גם לאפליקציית חנות יחידה וגם לארכיטקטורת **Multi-Tenant SaaS** (למשל שילוב עם django CMS ו-Saleor).

החבילה כוללת:
- **`django_hyp/`**: הספרייה הניתנת להתקנה (`HypClient`, `HypConfig`, `HypTransaction`, סיגנלים, Views מובנים ל-Callbacks ובדיקות יחידה).
- **`demo_project/`**: פרויקט Django מלא לבדיקה מקומית, כולל **סימולטור Mock HYP** מובנה שמדמה את התהליך המלא (`SIGN` → דף תשלום → `VERIFY`).

---

## הרצה מהירה (סביבת סימולציה מקומית)

```bash
# 1. יצירת סביבה והתקנת הספרייה במצב עריכה (Editable)
uv venv
source .venv/bin/activate
uv pip install -e .

# 2. יצירת מיגרציות והכנת בסיס הנתונים של הדמו
cd demo_project
python manage.py makemigrations django_hyp
python manage.py migrate

# 3. הרצת בדיקות היחידה של הספרייה
python manage.py test django_hyp

# 4. הפעלת שרת הדמו
python manage.py runserver
```

גלוש אל `http://127.0.0.1:8000/` ובדוק את שלושת התרחישים בסימולטור:
1. אישור עסקה תקינה (`CCode=0` + חתימה תקינה).
2. דימוי זיוף פרמטרים (אימות `VERIFY` ייכשל ויחסום את העסקה).
3. דחיית עסקה (`CCode=4`).

(ניתן להפעיל גם דרך `pip`: `python -m venv .venv && source .venv/bin/activate && pip install -e .`)

---

## מעבר למסוף HYP אמיתי (Live)

ללא שינוי קוד, דרך משתני סביבה:

```bash
export HYP_USE_MOCK=0
export HYP_TERMINAL_NUMBER="your_masof"
export HYP_API_KEY="your_api_key"
export HYP_PASSP="your_passp"
python manage.py runserver
```

---

## שימוש בסביבת Multi-Tenant SaaS

במקום להסתמך רק על משתנים גלובליים ב-`settings.py`, העבר `HypConfig` ייעודי לכל חנות/דייר:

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
    info="Store Order ORD-1001",
    email="customer@example.com",
    phone="0501234567",
    extra_params={"Fild1": tenant.id},
)
```

ב-Callbacks ניתן לרשת את `HypSuccessCallbackView` ו-`HypErrorCallbackView` ולדרוס את המתודה `get_hyp_config(self, request)` כדי לשלוף את הגדרות המסוף של הדייר המתאים.

---

## אבטחה ו-PCI DSS

המודל `HypTransaction` שומר אך ורק שדות אישור לא-רגישים (`Id`, `ACode`, `L4digit`, `CCode`). פרטי כרטיס מלאים (PAN), תוקף ו-CVV אינם עוברים ואינם נשמרים בשרת.

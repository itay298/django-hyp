class HypError(Exception):
    """שגיאת בסיס לכל פעולות הסליקה של HYP."""


class HypConnectionError(HypError):
    """כשל בתקשורת רשת מול שרתי HYP."""


class HypSignatureError(HypError):
    """HYP החזירו שגיאה בשלב יצירת החתימה (APISign / SIGN)."""


class HypVerificationError(HypError):
    """אימות העסקה מול HYP נכשל (APISign / VERIFY)."""

import re

class MessagesUtil:
    AMOUNT_RE = re.compile(
        r"(?:rs\.?|inr|₹)\s*(?:is\s*)?\d[\d,]*(?:\.\d{1,2})?",
        re.I,
    )
    TXN_RE = re.compile(
        r"\b(?:spent|debit(?:ed)?|credit(?:ed)?|withdrawn|received|paid|sent|"
        r"purchase(?:d)?|txn|transaction|upi|transferred)\b",
        re.I,
    )
    OTP_RE = re.compile(
        r"\b(?:otp|one[- ]time(?: password)?|verification code|security code)\b",
        re.I,
    )

    def is_bank_sms(self, message: str) -> bool:
        if not message or not message.strip():
            return False
        if self.OTP_RE.search(message):
            return False
        return bool(self.AMOUNT_RE.search(message) and self.TXN_RE.search(message))
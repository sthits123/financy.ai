from app.services.llm_service import process_message
from app.utils.message_util import MessagesUtil


def test_bank_transaction_is_detected():
    message = "Your account is debited Rs. 1,250.50 at Amazon."

    assert MessagesUtil().is_bank_sms(message)


def test_otp_message_is_not_a_transaction():
    message = "Your OTP is 482910. Do not share this code."

    assert not MessagesUtil().is_bank_sms(message)
    assert process_message(message) == {
        "is_transaction": False,
        "transaction_type": "unknown",
        "amount": None,
        "currency": "INR",
        "merchant": None,
    }


def test_transaction_fallback_returns_structured_json():
    message = "INR 500 has been credited to your account."

    assert process_message(message) == {
        "is_transaction": True,
        "transaction_type": "credit",
        "amount": 500.0,
        "currency": "INR",
        "merchant": None,
    }

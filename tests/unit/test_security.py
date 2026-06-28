import pytest
from app.security import sanitize_text

def test_sanitize_citizen_id():
    # Test citizen ID with dashes
    text_with_id = "ลูกค้าบัตรประจำตัวประชาชนเลขที่ 3-1204-56789-01-2 เข้ามาติดต่อ"
    sanitized = sanitize_text(text_with_id)
    assert "[REDACTED_CITIZEN_ID]" in sanitized
    assert "3-1204-56789-01-2" not in sanitized

    # Test citizen ID without dashes
    text_with_id_raw = "รหัสประจำตัวของเขาคือ 1234567890123"
    sanitized_raw = sanitize_text(text_with_id_raw)
    assert "[REDACTED_CITIZEN_ID]" in sanitized_raw
    assert "1234567890123" not in sanitized_raw

def test_sanitize_phone():
    # Test phone number with dashes
    text_with_phone = "เบอร์โทรศัพท์ติดต่อของเกษตรกรคือ 081-234-5678 โทรหาได้เลย"
    sanitized = sanitize_text(text_with_phone)
    assert "[REDACTED_PHONE]" in sanitized
    assert "081-234-5678" not in sanitized

    # Test phone number without dashes
    text_with_phone_raw = "โทร 0923456789 หรือ 0612345678"
    sanitized_raw = sanitize_text(text_with_phone_raw)
    assert "[REDACTED_PHONE]" in sanitized_raw
    assert "0923456789" not in sanitized_raw
    assert "0612345678" not in sanitized_raw

def test_sanitize_no_pii():
    text_no_pii = "สัญญาฉบับนี้จัดทำขึ้น ณ วันที่ 1 มกราคม 2568 โดยไม่มีข้อมูลลับ"
    sanitized = sanitize_text(text_no_pii)
    assert sanitized == text_no_pii

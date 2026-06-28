import re

# Regex for Thai Citizen ID: e.g. 1-2345-67890-12-3 or 1234567890123
THAI_CITIZEN_ID_PATTERN = re.compile(r'\b\d{1}-\d{4}-\d{5}-\d{2}-\d{1}\b|\b\d{13}\b')

# Regex for Thai Phone Numbers: e.g. 081-234-5678, 0923456789, 061-2345678
THAI_PHONE_PATTERN = re.compile(r'\b0[689]\d{1}-\d{3}-\d{4}\b|\b0[689]\d{1}-\d{4}-\d{3}\b|\b0[689]\d{8}\b')

def sanitize_text(text: str) -> str:
    """Sanitize the input text by masking sensitive PII (Thai Citizen ID and Phone Numbers).
    
    Args:
        text: The input text to be sanitized.
        
    Returns:
        The sanitized text with sensitive patterns replaced by redaction placeholders.
    """
    if not text:
        return ""
    
    # Redact Citizen ID
    sanitized = THAI_CITIZEN_ID_PATTERN.sub("[REDACTED_CITIZEN_ID]", text)
    
    # Redact Phone Number
    sanitized = THAI_PHONE_PATTERN.sub("[REDACTED_PHONE]", sanitized)
    
    return sanitized

import os
import logging
from typing import AsyncGenerator
from google.adk.models import Gemini
from google.genai import types

logger = logging.getLogger("FallbackModelClient")
logging.basicConfig(level=logging.INFO)

# ดึงชื่อโมเดลจาก environment หรือใช้ค่า default ตามลำดับ
PRIMARY_MODEL = os.environ.get("GEMINI_MODEL_PRIMARY", "gemini-2.5-flash")       # Gemini 3.5 Flash
SECONDARY_MODEL = os.environ.get("GEMINI_MODEL_SECONDARY", "gemini-2.0-flash")        # Gemini 2.0 Flash
TERTIARY_MODEL = os.environ.get("GEMINI_MODEL_TERTIARY", "gemini-2.0-flash-lite")   # Gemini 3.1 Flash Lite

class FallbackGemini(Gemini):
    """Custom Gemini ADK Model implementation that automatically handles model transitions 
    when encountering Quota Limits (429) or Authentication issues (403/400) across 3 models.
    """
    def __init__(self, *args, **kwargs):
        # ตั้งค่าโมเดลเริ่มต้น
        if "model" not in kwargs or not kwargs["model"]:
            kwargs["model"] = PRIMARY_MODEL
        super().__init__(*args, **kwargs)
        self._fallback_models = [PRIMARY_MODEL, SECONDARY_MODEL, TERTIARY_MODEL]
        self._current_model_index = 0
        self.model = self._fallback_models[0]

    def reset(self):
        """Reset the model fallback index to the primary model."""
        self._current_model_index = 0
        self.model = self._fallback_models[0]

    async def generate_content_async(self, llm_request, stream: bool = False):
        attempts = len(self._fallback_models)
        
        while self._current_model_index < attempts:
            active_model = self._fallback_models[self._current_model_index]
            self.model = active_model
            llm_request.model = active_model
            
            logger.info(f"FallbackGemini: Attempting generation using: {active_model} (attempt {self._current_model_index + 1}/{attempts})")
            
            try:
                # เรียกใช้คลาสแม่เพื่อส่ง API จริง
                async for response in super().generate_content_async(llm_request, stream):
                    yield response
                # ถ้ารันสำเร็จ ยุติลูปทันที
                return
            except Exception as e:
                err_str = str(e).lower()
                logger.warning(f"FallbackGemini: Model {active_model} failed. Error: {e}")
                
                # ตรวจสอบว่าเป็นข้อผิดพลาดเรื่องโควตา/Token/Key หรือไม่
                is_quota_or_key_error = (
                    "429" in err_str or 
                    "503" in err_str or
                    "unavailable" in err_str or
                    "resource_exhausted" in err_str or 
                    "rate_limit" in err_str or
                    "quota" in err_str or
                    "403" in err_str or
                    "400" in err_str or
                    "api_key_invalid" in err_str or
                    "not valid" in err_str or
                    "forbidden" in err_str or
                    "limit" in err_str
                )
                
                if is_quota_or_key_error:
                    self._current_model_index += 1
                    if self._current_model_index < attempts:
                        next_model = self._fallback_models[self._current_model_index]
                        logger.info(f"FallbackGemini: Limit hit on {active_model}. Switching automatically to fallback: {next_model}")
                        continue
                    else:
                        break
                
                # หากไม่ใช่ข้อผิดพลาดทางเทคนิคของ API ให้ยกเลิกและ raise ออกไป
                raise e
                
        # หากผ่านไปครบทั้ง 3 โมเดลแล้วยังพังทั้งหมด
        logger.error("FallbackGemini: All 3 models are completely exhausted!")
        raise ValueError("API KEY Token หมดแล้ว (API KEY Token is exhausted)")


def extract_text_with_fallback(client, content: bytes, mime_type: str, prompt: str, schema) -> types.GenerateContentResponse:
    """Helper function to perform text/structure extraction with fallback logic for standard GenAI SDK."""
    fallback_models = [PRIMARY_MODEL, SECONDARY_MODEL, TERTIARY_MODEL]
    attempts = len(fallback_models)
    
    for i, model_name in enumerate(fallback_models):
        logger.info(f"extract_text_with_fallback: Trying model {model_name} ({i+1}/{attempts})...")
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=[
                    types.Part.from_bytes(
                        data=content,
                        mime_type=mime_type,
                    ),
                    prompt
                ],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=schema,
                )
            )
            return response
        except Exception as e:
            err_str = str(e).lower()
            logger.warning(f"extract_text_with_fallback: Model {model_name} failed. Error: {e}")
            
            is_quota_or_key_error = (
                "429" in err_str or 
                "503" in err_str or
                "unavailable" in err_str or
                "resource_exhausted" in err_str or 
                "rate_limit" in err_str or
                "quota" in err_str or
                "403" in err_str or
                "400" in err_str or
                "api_key_invalid" in err_str or
                "not valid" in err_str or
                "forbidden" in err_str or
                "limit" in err_str
            )
            
            if is_quota_or_key_error and i < (attempts - 1):
                logger.info(f"extract_text_with_fallback: API limit hit. Trying next model.")
                continue
            raise e
            
    logger.error("extract_text_with_fallback: All 3 models failed!")
    raise ValueError("API KEY Token หมดแล้ว (API KEY Token is exhausted)")

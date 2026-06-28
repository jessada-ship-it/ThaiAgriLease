import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from app.model_client import FallbackGemini, PRIMARY_MODEL, SECONDARY_MODEL
from google.genai import types

class DummyChunk:
    def __init__(self, text):
        self.text = text
        self.partial = False
        self.finish_reason = None

@pytest.mark.asyncio
async def test_fallback_success_on_first_model():
    # Test when the primary model works fine on the first attempt
    model = FallbackGemini()
    llm_request = MagicMock()
    
    async def mock_generate_content_async(*args, **kwargs):
        yield DummyChunk("Hello from model")

    with patch('google.adk.models.Gemini.generate_content_async', side_effect=mock_generate_content_async):
        responses = []
        async for resp in model.generate_content_async(llm_request):
            responses.append(resp.text)
        
        assert responses == ["Hello from model"]
        assert model._current_model_index == 0
        assert model.model == PRIMARY_MODEL


@pytest.mark.asyncio
async def test_fallback_transitions_on_rate_limit():
    # Test when the primary model fails with a 429 error, but the secondary model succeeds
    model = FallbackGemini()
    llm_request = MagicMock()
    
    call_count = 0
    async def mock_generate_content_async_fail_then_succeed(*args, **kwargs):
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            raise Exception("API error 429: Resource Exhausted")
        else:
            yield DummyChunk("Hello from secondary model")

    with patch('google.adk.models.Gemini.generate_content_async', side_effect=mock_generate_content_async_fail_then_succeed):
        responses = []
        async for resp in model.generate_content_async(llm_request):
            responses.append(resp.text)
            
        assert responses == ["Hello from secondary model"]
        assert model._current_model_index == 1
        assert model.model == SECONDARY_MODEL
        assert call_count == 2


@pytest.mark.asyncio
async def test_fallback_exhaustion():
    # Test when all 3 models fail, raising API KEY Token หมดแล้ว
    model = FallbackGemini()
    llm_request = MagicMock()
    
    async def mock_generate_content_async_all_fail(*args, **kwargs):
        if False:
            yield None
        raise Exception("API error 429: Resource Exhausted")

    with patch('google.adk.models.Gemini.generate_content_async', side_effect=mock_generate_content_async_all_fail):
        with pytest.raises(ValueError) as excinfo:
            async for resp in model.generate_content_async(llm_request):
                pass
        assert "API KEY Token หมดแล้ว" in str(excinfo.value)
        assert model._current_model_index == 3


import json
import pytest
from unittest.mock import patch
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.adk.agents.run_config import RunConfig, StreamingMode
from google.genai import types

from app.agent import root_workflow

class DummyUsageMetadata:
    def __init__(self):
        self.prompt_token_count = 100
        self.candidates_token_count = 50
        self.total_token_count = 150
        self.tool_use_prompt_token_count = 0
        self.cached_content_prompt_token_count = 0
        self.cached_content_token_count = 0
        self.thoughts_token_count = 0
    def model_dump(self, *args, **kwargs):
        return {
            "prompt_token_count": self.prompt_token_count,
            "candidates_token_count": self.candidates_token_count,
            "total_token_count": self.total_token_count,
            "tool_use_prompt_token_count": self.tool_use_prompt_token_count,
            "cached_content_token_count": self.cached_content_token_count,
            "thoughts_token_count": self.thoughts_token_count,
        }

class DummyChunk:
    def __init__(self, text):
        self.text = text
        self.partial = False
        self.finish_reason = None
        self.model_version = "gemini-2.5-flash"
        self.usage_metadata = DummyUsageMetadata()
        self.content = types.Content(parts=[types.Part.from_text(text=text)])
    def model_dump(self, *args, **kwargs):
        return {
            "text": self.text,
            "finish_reason": self.finish_reason,
            "model_version": self.model_version,
            "usage_metadata": self.usage_metadata.model_dump(),
            "content": {
                "role": "model",
                "parts": [{"text": self.text}]
            }
        }

@pytest.mark.asyncio
async def test_workflow_compliant_contract():
    # 1. Test case: Compliant contract and low damage (no rent reduction)
    payload = {
        "contract_text": "สัญญาเช่าที่ดินทำนาปลูกข้าวแปลงโฉนด 9876 กำหนดระยะเวลาเช่าไว้มีกำหนด 6 ปี อัตราค่าเช่าปีละ 4,000 บาท สิทธิ์การเช่าตกทอดแก่ทายาท",
        "province": "Nakhon Ratchasima",
        "crop": "rice",
        "actual_yield_kg_per_rai": 380, # Normal Nakhon Ratchasima rice yield is 420. Damage is 9.5%
        "standard_rent": 4000.0
    }
    
    auditor_response = (
        "# 🌾 รายงานผลการตรวจสอบสัญญาเช่าที่นา (Lease Audit Report)\n"
        "## 📌 สรุปผลการประเมินภาพรวม: ✅ สัญญานี้ถูกต้องตามกฎหมายและเป็นธรรมทุกประการ (ถูก)\n"
        "### 📊 ตารางสรุปการประเมินความสอดคล้องทางกฎหมาย (Legal Compliance Evaluation Summary Table)\n"
        "| หัวข้อข้อตกลงในสัญญา | ผลการประเมิน | สาระสำคัญตาม พ.ร.บ. การเช่าที่ดินฯ 2524 | สิ่งที่ชาวนาควรทำ / สิทธิ์สู้เรื่อง |\n"
        "| **ระยะเวลาเช่าที่นา** | ✅ ถูกต้องตามกฎหมาย | ขั้นต่ำ 6 ปี | ทำกินได้ยาวนานครบ 6 ปี |\n"
        "| **สิทธิ์เมื่อผู้เช่าเสียชีวิต** | ✅ ถูกต้องตามกฎหมาย | ตกทอดถึงทายาท | ทายาททำกินต่อได้ |\n"
        "| **เงื่อนไขการเลิกสัญญา/ขับไล่** | ✅ ถูกต้องตามกฎหมาย | ค้างเต็ม 2 ปี | ได้รับความคุ้มครอง |\n"
        "| **การลดค่าเช่าจากภัยพิบัติ** | ℹ️ ไม่ได้ขอลด | คุ้มครองมาตรา 43 | ชำระ 4,000 บาท |"
    )
    
    async def mock_generate_content_async(llm_request, *args, **kwargs):
        yield DummyChunk(auditor_response)
            
    with patch('google.adk.models.Gemini.generate_content_async', side_effect=mock_generate_content_async):
        session_service = InMemorySessionService()
        session = session_service.create_session_sync(user_id="test_user", app_name="thai_agri_lease")
        runner = Runner(agent=root_workflow, session_service=session_service, app_name="thai_agri_lease")
        
        user_msg = types.Content(
            role="user", parts=[types.Part.from_text(text=json.dumps(payload))]
        )
        
        events = list(
            runner.run(
                new_message=user_msg,
                user_id="test_user",
                session_id=session.id,
                run_config=RunConfig(streaming_mode=StreamingMode.NONE, max_llm_calls=15)
            )
        )
        
        final_text = ""
        for event in events:
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        text = part.text
                        if "# 🌾 รายงาน" in text or "ไม่ใช่สัญญาเช่าที่ดินเพื่อเกษตรกรรม" in text:
                            final_text = text
                        elif not final_text:
                            final_text = text
                        
        assert "รายงานผลการตรวจสอบสัญญาเช่าที่นา" in final_text
        assert "สัญญานี้ถูกต้องตามกฎหมาย" in final_text
        assert "4,000" in final_text


@pytest.mark.asyncio
async def test_workflow_violating_contract_severe_disaster():
    # 2. Test case: Violating contract and severe damage (100% rent reduction)
    payload = {
        "contract_text": "สัญญาเช่าที่นาทำนาปี กำหนดเช่า 2 ปี หากผู้เช่าเสียชีวิตสัญญาสิ้นสุดทันที หากเบี้ยวค่าเช่า 30 วันไล่ผู้เช่าได้",
        "province": "Suphan Buri",
        "crop": "rice",
        "actual_yield_kg_per_rai": 200, # Normal Suphan Buri rice yield is 720. Damage is 72.2% (> 66.66%)
        "standard_rent": 5000.0
    }
    
    auditor_response = (
        "# 🌾 รายงานผลการตรวจสอบสัญญาเช่าที่นา (Lease Audit Report)\n"
        "## 📌 สรุปผลการประเมินภาพรวม: ❌ สัญญานี้ผิดกฎหมายและมีข้อตกลงไม่เป็นธรรม (ผิด)\n"
        "### 📊 ตารางสรุปการประเมินความสอดคล้องทางกฎหมาย (Legal Compliance Evaluation Summary Table)\n"
        "| หัวข้อข้อตกลงในสัญญา | ผลการประเมิน | สาระสำคัญตาม พ.ร.บ. การเช่าที่ดินฯ 2524 | สิ่งที่ชาวนาควรทำ / สิทธิ์สู้เรื่อง |\n"
        "| **ระยะเวลาเช่าที่นา** | ❌ ขัดต่อกฎหมาย | ขั้นต่ำ 6 ปี | สัญญายังคุ้มครองครบ 6 ปี |\n"
        "| **สิทธิ์เมื่อผู้เช่าเสียชีวิต** | ❌ ขัดต่อกฎหมาย | ตกทอดถึงทายาท | ทายาททำกินต่อได้ทันที |"
    )
    
    async def mock_generate_content_async(llm_request, *args, **kwargs):
        yield DummyChunk(auditor_response)

    with patch('google.adk.models.Gemini.generate_content_async', side_effect=mock_generate_content_async):
        session_service = InMemorySessionService()
        session = session_service.create_session_sync(user_id="test_user", app_name="thai_agri_lease")
        runner = Runner(agent=root_workflow, session_service=session_service, app_name="thai_agri_lease")
        
        user_msg = types.Content(
            role="user", parts=[types.Part.from_text(text=json.dumps(payload))]
        )
        
        events = list(
            runner.run(
                new_message=user_msg,
                user_id="test_user",
                session_id=session.id,
                run_config=RunConfig(streaming_mode=StreamingMode.NONE, max_llm_calls=15)
            )
        )
        
        final_text = ""
        for event in events:
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        text = part.text
                        if "# 🌾 รายงาน" in text or "ไม่ใช่สัญญาเช่าที่ดินเพื่อเกษตรกรรม" in text:
                            final_text = text
                        elif not final_text:
                            final_text = text
                        
        assert "รายงานผลการตรวจสอบสัญญาเช่าที่นา" in final_text
        assert "สัญญานี้ผิดกฎหมาย" in final_text


@pytest.mark.asyncio
async def test_workflow_invalid_contract():
    # 3. Test case: Non-lease document (short circuit check)
    payload = {
        "contract_text": "ใบเสร็จรับเงิน ค่าซ่อมรถยนต์ 1,500 บาท อู่ช่างเอกการช่าง",
        "province": "Suphan Buri",
        "crop": "rice",
        "actual_yield_kg_per_rai": 200,
        "standard_rent": 5000.0
    }
    
    invalid_response = "เอกสารนี้ไม่ใช่สัญญาเช่าที่ดินเพื่อเกษตรกรรมตาม พ.ร.บ. การเช่าที่ดินเพื่อเกษตรกรรม พ.ศ. 2524"
    
    async def mock_generate_content_async(llm_request, *args, **kwargs):
        yield DummyChunk(invalid_response)

    with patch('google.adk.models.Gemini.generate_content_async', side_effect=mock_generate_content_async):
        session_service = InMemorySessionService()
        session = session_service.create_session_sync(user_id="test_user", app_name="thai_agri_lease")
        runner = Runner(agent=root_workflow, session_service=session_service, app_name="thai_agri_lease")
        
        user_msg = types.Content(
            role="user", parts=[types.Part.from_text(text=json.dumps(payload))]
        )
        
        events = list(
            runner.run(
                new_message=user_msg,
                user_id="test_user",
                session_id=session.id,
                run_config=RunConfig(streaming_mode=StreamingMode.NONE, max_llm_calls=15)
            )
        )
        
        final_text = ""
        for event in events:
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        text = part.text
                        if "# 🌾 รายงาน" in text or "ไม่ใช่สัญญาเช่าที่ดินเพื่อเกษตรกรรม" in text:
                            final_text = text
                        elif not final_text:
                            final_text = text
                        
        assert "ไม่ใช่สัญญาเช่าที่ดินเพื่อเกษตรกรรม" in final_text
        assert "รายงานผลการตรวจสอบสัญญาเช่าที่นา" not in final_text


@pytest.mark.asyncio
async def test_workflow_section_53_and_36_advocacy():
    # 4. Test case: Contract violating Section 53 and Section 36
    payload = {
        "contract_text": "ผู้ให้เช่ามีสิทธิ์ขายที่ดินทันทีโดยไม่ต้องแจ้งสิทธิ์การเสนอซื้อรายแรกให้แก่ผู้เช่า และผู้เช่าตกลงไม่ขอรับเงินชดเชยค่าปรับปรุงบำรุงดินใดๆ เมื่อสิ้นสุดสัญญาเช่า",
        "province": "Suphan Buri",
        "crop": "rice",
        "actual_yield_kg_per_rai": None,
        "standard_rent": 5000.0
    }
    
    auditor_response = (
        "# 🌾 รายงานผลการตรวจสอบสัญญาเช่าที่นา (Lease Audit Report)\n"
        "## 📌 สรุปผลการประเมินภาพรวม: ❌ สัญญานี้ผิดกฎหมายและมีข้อตกลงไม่เป็นธรรม (ผิด)\n"
        "มาตรา 53 สิทธิ์เสนอซื้อแรก และมาตรา 36 เงินชดเชยค่าปรับปรุงบำรุงดิน"
    )
    
    async def mock_generate_content_async(llm_request, *args, **kwargs):
        yield DummyChunk(auditor_response)
            
    with patch('google.adk.models.Gemini.generate_content_async', side_effect=mock_generate_content_async):
        session_service = InMemorySessionService()
        session = session_service.create_session_sync(user_id="test_user", app_name="thai_agri_lease")
        runner = Runner(agent=root_workflow, session_service=session_service, app_name="thai_agri_lease")
        
        user_msg = types.Content(
            role="user", parts=[types.Part.from_text(text=json.dumps(payload))]
        )
        
        events = list(
            runner.run(
                new_message=user_msg,
                user_id="test_user",
                session_id=session.id,
                run_config=RunConfig(streaming_mode=StreamingMode.NONE, max_llm_calls=15)
            )
        )
        
        final_text = ""
        for event in events:
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        text = part.text
                        if "# 🌾 รายงาน" in text or "ไม่ใช่สัญญาเช่าที่ดินเพื่อเกษตรกรรม" in text:
                            final_text = text
                        elif not final_text:
                            final_text = text
                        
        assert "รายงานผลการตรวจสอบสัญญาเช่าที่นา" in final_text
        assert "มาตรา 53" in final_text
        assert "มาตรา 36" in final_text

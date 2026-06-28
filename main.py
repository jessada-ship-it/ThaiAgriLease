import os
import json
import traceback
import io
from typing import Optional
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import uvicorn
from pypdf import PdfReader

from app.model_client import extract_text_with_fallback
from app.agent import model

app = FastAPI(title="ThaiAgriLease API", version="1.0.0")

# Request Model
class AuditRequest(BaseModel):
    contract_text: str
    province: Optional[str] = None
    crop: Optional[str] = None
    actual_yield_kg_per_rai: Optional[float] = None
    standard_rent: float = 0.0

class ExtractedContractData(BaseModel):
    text: str
    province: Optional[str] = None
    crop: Optional[str] = None
    actual_yield_kg_per_rai: Optional[float] = None
    standard_rent: Optional[float] = None


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    """สกัดข้อความภาษาไทยและอังกฤษจากไฟล์ PDF โดยใช้ pypdf ในเครื่อง (Local Extraction)"""
    text_content = ""
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        for page in reader.pages:
            text = page.extract_text()
            if text:
                text_content += text + "\n"
    except Exception as e:
        print(f"Error extracting text with pypdf: {e}")
    return text_content.strip()


@app.post("/api/extract-text")
async def extract_text(file: UploadFile = File(...)):
    # Reset model fallback index at the start of each request
    model.reset()
    try:
        content = await file.read()
        mime_type = file.content_type
        filename_lower = file.filename.lower()
        base_dir = os.path.dirname(os.path.abspath(__file__))
        
        # ตรวจสอบประเภทไฟล์
        allowed_types = ["application/pdf", "image/png", "image/jpeg", "image/jpg", "image/webp"]
        if mime_type not in allowed_types:
            if filename_lower.endswith(".pdf"):
                mime_type = "application/pdf"
            elif filename_lower.endswith((".png", ".jpg", ".jpeg", ".webp")):
                mime_type = "image/png"
            else:
                raise HTTPException(
                    status_code=400, 
                    detail="รองรับเฉพาะไฟล์ PDF และรูปภาพเท่านั้น (.pdf, .png, .jpg, .jpeg, .webp) / Supports PDF and images only"
                )
                
        # 2. ทำการสกัดข้อความจาก PDF ภาษาไทยก่อนหากเป็น PDF
        extracted_text = ""
        if mime_type == "application/pdf":
            extracted_text = extract_text_from_pdf_bytes(content)
            from app.security import sanitize_text
            extracted_text = sanitize_text(extracted_text)
            
        # 3. เตรียมคำสั่ง Prompt เพื่อให้ AI ดึงข้อมูลสำคัญ
        prompt = (
            "คุณคือผู้ช่วยสกัดข้อความสัญญาภาษาไทย (Thai legal assistant) "
            "กรุณาประมวลผลข้อความและส่งข้อมูลกลับเป็น JSON ดังนี้:\n"
            "1. ดึงข้อความในสัญญาเช่านาออกมาทั้งหมดในฟิลด์ 'text'\n"
            "2. ระบุจังหวัดที่ตั้งที่ดินนา จากตัวเลือกต่อไปนี้เป็นภาษาอังกฤษในฟิลด์ 'province':\n"
            "   - 'Suphan Buri' (สุพรรณบุรี)\n"
            "   - 'Sing Buri' (สิงห์บุรี)\n"
            "   - 'Nakhon Ratchasima' (นครราชสีมา)\n"
            "   - 'Khon Kaen' (ขอนแก่น)\n"
            "   - 'Chiang Mai' (เชียงใหม่)\n"
            "   - 'Surat Thani' (สุราษฎร์ธานี)\n"
            "3. ระบุประเภทพืชที่ปลูกเป็นภาษาอังกฤษในฟิลด์ 'crop':\n"
            "   - 'rice' (ข้าว)\n"
            "   - 'sugarcane' (อ้อย)\n"
            "   - 'cassava' (มันสำปะหลัง)\n"
            "   - 'maize' (ข้าวโพดเลี้ยงสัตว์)\n"
            "4. ดึงผลผลิตจริงต่อไร่ (actual yield in kg/rai) ในฟิลด์ 'actual_yield_kg_per_rai' (ถ้ามีระบุ)\n"
            "5. ดึงจำนวนเงินค่าเช่าปกติประจำปีในฟิลด์ 'standard_rent' (ถ้ามีระบุ)\n"
            "หากหาข้อมูลฟิลด์ใดไม่พบในเอกสารให้ใส่เป็น null"
        )
        
        # เริ่มเรียกใช้ Google GenAI Client พร้อมระบบ Fallback 3 โมเดล
        from google import genai
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise HTTPException(status_code=500, detail="ยังไม่ได้ตั้งค่า GEMINI_API_KEY ในระบบ (GEMINI_API_KEY is missing)")
            
        client = genai.Client(api_key=api_key)
        
        try:
            # หากดึงข้อความจาก PDF ได้แล้ว ให้ส่งข้อความดิบไปให้โมเดลประหยัด Token
            if extracted_text:
                logger_prompt = f"เอกสารสัญญาข้อความดิบมีดังนี้:\n\n{extracted_text}\n\n{prompt}"
                response = extract_text_with_fallback(
                    client=client,
                    content=logger_prompt.encode("utf-8"),
                    mime_type="text/plain",
                    prompt="กรุณาวิเคราะห์เอกสารสัญญาเช่าและสกัดข้อมูลให้อยู่ในโครงสร้าง JSON",
                    schema=ExtractedContractData
                )
            else:
                # หากเป็นรูปภาพ หรือ PDF สแกนที่ดึงข้อความไม่ได้เลย ให้ส่งไฟล์ไบนารีเข้าไปตรงๆ
                response = extract_text_with_fallback(
                    client=client,
                    content=content,
                    mime_type=mime_type,
                    prompt=prompt,
                    schema=ExtractedContractData
                )
            
            try:
                result = json.loads(response.text)
                if not isinstance(result, dict):
                    result = {}
            except Exception as json_err:
                print(f"Error parsing Gemini JSON response: {json_err}. Raw text: {response.text}")
                result = {}
                
            # Populating defaults and ensuring no key errors
            from app.security import sanitize_text
            final_data = {
                "text": sanitize_text(result.get("text") or extracted_text or ""),
                "province": result.get("province") or None,
                "crop": result.get("crop") or None,
                "actual_yield_kg_per_rai": result.get("actual_yield_kg_per_rai"),
                "standard_rent": result.get("standard_rent")
            }
            
            # Ensure types are correct
            if final_data["actual_yield_kg_per_rai"] is not None:
                try:
                    final_data["actual_yield_kg_per_rai"] = float(final_data["actual_yield_kg_per_rai"])
                except ValueError:
                    final_data["actual_yield_kg_per_rai"] = None
            if final_data["standard_rent"] is not None:
                try:
                    final_data["standard_rent"] = float(final_data["standard_rent"])
                except ValueError:
                    final_data["standard_rent"] = 0.0
            else:
                final_data["standard_rent"] = 0.0
                
            return final_data

        except ValueError as ve:
            # กรณีโมเดลล้มเหลวหมดทั้ง 3 รุ่น
            raise HTTPException(
                status_code=429, 
                detail="API KEY Token หมดแล้ว (API KEY Token is exhausted)"
            )
        except Exception as e:
            raise HTTPException(
                status_code=500, 
                detail=f"เกิดข้อผิดพลาดในการประมวลผลโมเดล: {str(e)}"
            )

    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Internal Server Error: {str(e)}")


@app.post("/api/audit")
async def audit_contract(req: AuditRequest):
    # Reset model fallback index at the start of each request
    model.reset()
    try:
        from app.agent import root_workflow
        from google.adk.runners import Runner
        from google.adk.sessions import InMemorySessionService
        from google.adk.agents.run_config import RunConfig, StreamingMode
        from google.genai import types
        
        session_service = InMemorySessionService()
        session = session_service.create_session_sync(user_id="web_user", app_name="thai_agri_lease")
        runner = Runner(agent=root_workflow, session_service=session_service, app_name="thai_agri_lease")
        
        from app.security import sanitize_text
        payload = {
            "contract_text": sanitize_text(req.contract_text),
            "province": req.province,
            "crop": req.crop,
            "actual_yield_kg_per_rai": req.actual_yield_kg_per_rai,
            "standard_rent": req.standard_rent
        }
        
        user_msg_text = json.dumps(payload)
        message = types.Content(
            role="user", parts=[types.Part.from_text(text=user_msg_text)]
        )
        
        # รัน ADK workflow
        try:
            events = list(
                runner.run(
                    new_message=message,
                    user_id="web_user",
                    session_id=session.id,
                    run_config=RunConfig(streaming_mode=StreamingMode.NONE, max_llm_calls=15),
                )
            )
        except ValueError as ve:
            if "API KEY Token หมดแล้ว" in str(ve):
                raise HTTPException(
                    status_code=429, 
                    detail="API KEY Token หมดแล้ว (API KEY Token is exhausted)"
                )
            raise HTTPException(status_code=500, detail=str(ve))
        except Exception as e:
            err_str = str(e).lower()
            if "api key tokenหมดแล้ว" in err_str or "api key token is exhausted" in err_str or "exhausted" in err_str or "429" in err_str or "resource_exhausted" in err_str:
                raise HTTPException(
                    status_code=429, 
                    detail="API KEY Token หมดแล้ว (API KEY Token is exhausted)"
                )
            raise HTTPException(status_code=500, detail=f"เกิดข้อผิดพลาดในการรันระบบเอเจนต์: {str(e)}")
            
        response_text = ""
        error_msg = None
        final_report_event_text = ""
        for event in events:
            if event.error_message:
                error_msg = event.error_message
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        text = part.text
                        if "# 🌾 รายงาน" in text or "ไม่ใช่สัญญาเช่าที่ดินเพื่อเกษตรกรรม" in text:
                            final_report_event_text = text
                        elif not final_report_event_text:
                            final_report_event_text = text
                            
        response_text = final_report_event_text
                        
        if error_msg:
            err_str = error_msg.lower()
            if "token หมดแล้ว" in err_str or "exhausted" in err_str or "429" in err_str or "resource_exhausted" in err_str or "403" in err_str:
                raise HTTPException(
                    status_code=429,
                    detail="API KEY Token หมดแล้ว (API KEY Token is exhausted)"
                )
            raise HTTPException(status_code=500, detail=f"เกิดข้อผิดพลาดจากโมเดล AI: {error_msg}")
            
        if not response_text:
            raise HTTPException(status_code=500, detail="ไม่สามารถสร้างผลการตรวจสอบได้จากโมเดล AI")
            
        return {"report": response_text}
        
    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        err_str = str(e).lower()
        if "token หมดแล้ว" in err_str or "exhausted" in err_str or "429" in err_str or "resource_exhausted" in err_str or "403" in err_str:
            raise HTTPException(
                status_code=429,
                detail="API KEY Token หมดแล้ว (API KEY Token is exhausted)"
            )
        raise HTTPException(status_code=500, detail=str(e))

# ตั้งค่าการเรียกใช้ static files (สำหรับแสดงผลหน้าแดชบอร์ด)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

@app.get("/")
async def get_index():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))

# Mount dynamic frontend static resources
app.mount("/", StaticFiles(directory=FRONTEND_DIR), name="static")

if __name__ == "__main__":
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)

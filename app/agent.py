import sys
import os
import json
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

# Add project root to sys.path to resolve mcp_server imports
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.workflow import Workflow, node
from google.adk.agents.context import Context
from google.adk.events.event import Event
from google.genai import types
from typing import Any

from mcp_server import get_legal_clauses
from app.model_client import FallbackGemini

# ใช้ FallbackGemini เป็นโมเดลหลักที่จะสลับ 3 โมเดลอัตโนมัติหาก Token หมด
model = FallbackGemini(
    retry_options=types.HttpRetryOptions(attempts=3),
)

def compute_disaster_relief_python(province: str, crop: str, actual_yield: float, standard_rent: float) -> str:
    """คำนวณการลดค่าเช่าตามมาตรา 43 ใน Python โดยตรง เพื่อความรวดเร็วระดับมิลลิวินาที"""
    if not province or not crop or actual_yield is None:
        return "*ไม่ได้ระบุข้อมูลภัยพิบัติเข้ามาในระบบ จึงไม่ได้คำนวณการลดหย่อนค่าเช่า*"
        
    try:
        yields_path = os.path.join(os.path.dirname(__file__), "..", "database", "regional_yields.json")
        with open(yields_path, "r", encoding="utf-8") as f:
            data = json.load(f)
        yields = data.get("yields", {})
        
        found_province = None
        for p in yields.keys():
            if p.lower() == province.lower():
                found_province = p
                break
        if not found_province:
            return f"*ไม่พบข้อมูลผลผลิตเฉลี่ยของจังหวัด {province} ในระบบ*"
            
        crop_yields = yields[found_province]
        found_crop = None
        for c in crop_yields.keys():
            if c.lower() == crop.lower():
                found_crop = c
                break
        if not found_crop:
            return f"*ไม่พบข้อมูลพืช {crop} สำหรับจังหวัด {province}*"
            
        avg_yield = float(crop_yields[found_crop])
        damage_ratio = (avg_yield - actual_yield) / avg_yield
        
        lines = []
        lines.append(f"- **จังหวัด**: {province} | **ชนิดพืช**: {crop}")
        lines.append(f"- **ผลผลิตเฉลี่ยปกติของจังหวัด**: {avg_yield:,.2f} กก./ไร่")
        lines.append(f"- **ผลผลิตจริงที่ได้ในรอบนี้**: {actual_yield:,.2f} กก./ไร่")
        lines.append(f"- **สัดส่วนความเสียหาย**: {damage_ratio * 100:.2f}%")
        
        if damage_ratio > (2.0 / 3.0): # > 66.66%
            lines.append(f"- **สรุปสิทธิ์ตามมาตรา 43**: ผลผลิตเสียหายเกิน 2 ใน 3 (เกิน 66.66%) **เกษตรกรได้รับสิทธิ์งดเว้นค่าเช่า 100% (ไม่ต้องจ่ายค่าเช่าปีนี้เลย)**")
        elif damage_ratio > 0.25: # > 25%
            reduction_percent = damage_ratio * 100.0
            final_rent = standard_rent * (1.0 - damage_ratio)
            lines.append(f"- **สรุปสิทธิ์ตามมาตรา 43**: ผลผลิตเสียหายเกิน 25% **ได้รับการปรับลดค่าเช่าลง {reduction_percent:.2f}%** (จากค่าเช่าปกติ {standard_rent:,.2f} บาท เหลือชำระจริงเพียง **{final_rent:,.2f} บาท**)")
        else:
            lines.append(f"- **สรุปสิทธิ์ตามมาตรา 43**: ผลผลิตเสียหายไม่เกิน 25% **ไม่ได้รับการปรับลดค่าเช่าประจำปีนี้** (ชำระค่าเช่าตามปกติ {standard_rent:,.2f} บาท)")
            
        return "\n".join(lines)
    except Exception as e:
        return f"*เกิดข้อผิดพลาดในการคำนวณภัยพิบัติ: {str(e)}*"


# 1. Node: Preprocess contract text (sanitize PII, compute math in Python, and setup state)
@node
def preprocess_contract(ctx: Context, node_input: Any):
    """Preprocess the input, mask PII, compute disaster math instantly, and initialize prompt."""
    if hasattr(node_input, "content") and node_input.content:
        node_input = node_input.content
    if hasattr(node_input, "parts") and node_input.parts:
        parts_text = []
        for part in node_input.parts:
            if hasattr(part, "text") and part.text:
                parts_text.append(part.text)
        node_input = "".join(parts_text)

    contract_text = ""
    province = None
    crop = None
    actual_yield = None
    standard_rent = 0.0
    
    if isinstance(node_input, dict):
        contract_text = node_input.get("contract_text", "")
        province = node_input.get("province")
        crop = node_input.get("crop")
        actual_yield = node_input.get("actual_yield_kg_per_rai")
        standard_rent = node_input.get("standard_rent", 0.0)
    elif isinstance(node_input, str):
        try:
            parsed = json.loads(node_input)
            if isinstance(parsed, dict):
                contract_text = parsed.get("contract_text", "")
                province = parsed.get("province")
                crop = parsed.get("crop")
                actual_yield = parsed.get("actual_yield_kg_per_rai")
                standard_rent = parsed.get("standard_rent", 0.0)
            else:
                contract_text = node_input
        except Exception:
            contract_text = node_input
            
    from app.security import sanitize_text
    sanitized_contract = sanitize_text(contract_text)
    
    ctx.state["contract_text"] = sanitized_contract
    ctx.state["province"] = province
    ctx.state["crop"] = crop
    ctx.state["actual_yield_kg_per_rai"] = actual_yield
    ctx.state["standard_rent"] = standard_rent
    
    # คำนวณภัยพิบัติใน Python ทันที (0ms delay)
    disaster_summary = compute_disaster_relief_python(province, crop, actual_yield, standard_rent)
    ctx.state["disaster_summary"] = disaster_summary

    prompt = (
        f"โปรดทำการตรวจสอบสัญญาเช่าที่นาฉบับนี้อย่างละเอียด และสร้างรายงานสรุปภาษาไทยตามโครงสร้างที่กำหนด\n\n"
        f"ข้อมูลภัยพิบัติและการคำนวณสิทธิ์ลดค่าเช่า (ถ้ามี):\n{disaster_summary}\n\n"
        f"เนื้อหาสัญญาที่จะตรวจสอบ:\n{sanitized_contract}"
    )
    yield Event(message=prompt)


# 2. Agent: LeaseAuditor (Audits contract and generates unified synchronized report)
lease_auditor_agent = Agent(
    name="LeaseAuditor",
    model=model,
    instruction=(
        "คุณคือผู้เชี่ยวชาญตรวจสอบสัญญาเช่าที่นาตาม พ.ร.บ. การเช่าที่ดินเพื่อเกษตรกรรม พ.ศ. 2524 (พ.ร.บ. คชก.)\n"
        "ในการปฏิบัติงาน คุณได้รับการฝึกฝนและประยุกต์ใช้ชุดทักษะเอเจนต์ 4 ด้าน (.agents/skills/) อย่างเคร่งครัด ได้แก่:\n"
        "1. document-preflight-validation: ตรวจสอบและจำแนกประเภทเอกสารเบื้องต้น\n"
        "2. lease-legal-compliance-audit: ตรวจสอบความสอดคล้องทางกฎหมาย 6 มาตราหลัก (มาตรา 26, 27, 43, 46, 53, 36)\n"
        "3. disaster-rent-relief-calculation: ประมวลผลสิทธิ์ลดค่าเช่าจากภัยธรรมชาติ\n"
        "4. farmers-rights-advocacy: ร่างหนังสือยื่นสู้สิทธิ์ทางกฎหมายเป็นภาษาไทยที่เป็นทางการ\n\n"
        "ขั้นตอนสำคัญที่สุด (CRITICAL FIRST STEP): ตรวจสอบก่อนว่าเอกสารนี้เป็นสัญญาเช่าที่นาหรือไม่ หากไม่ใช่สัญญาเช่าที่นา (เช่น ใบเสร็จรับเงิน ค่าซ่อมรถ สัญญาเช่ารถ หรือบทความทั่วไป) ให้หยุดการตรวจสอบทันทีและตอบเฉพาะข้อความนี้เท่านั้น:\n"
        "\"เอกสารนี้ไม่ใช่สัญญาเช่าที่ดินเพื่อเกษตรกรรมตาม พ.ร.บ. การเช่าที่ดินเพื่อเกษตรกรรม พ.ศ. 2524\"\n\n"
        "หากเป็นสัญญาเช่าที่นา ให้วิเคราะห์ข้อสัญญาเทียบกับข้อกฎหมายหลักทั้ง 6 ประเด็น (มาตรา 26 เช่าขั้นต่ำ 6 ปี, มาตรา 27 ตกทอดมรดกทายาท, มาตรา 46 ค้างชำระเต็ม 2 ปีถึงไล่ออกได้, มาตรา 43 ลดค่าเช่าภัยพิบัติ, มาตรา 53 แจ้งสิทธิซื้อรายแรก 30 วัน, มาตรา 36 ชดเชยปรับปรุงที่นา) และสร้างรายงานสรุปภาษาไทยที่เข้าใจง่ายสำหรับชาวนา โดยใช้โครงสร้างนี้เท่านั้น:\n\n"
        "# 🌾 รายงานผลการตรวจสอบสัญญาเช่าที่นา (Lease Audit Report)\n"
        "รายงานนี้จัดทำขึ้นโดยระบบปัญญาประดิษฐ์ ThaiAgriLease เพื่อปกป้องสิทธิ์และคุ้มครองเกษตรกรตาม พ.ร.บ. การเช่าที่ดินเพื่อเกษตรกรรม พ.ศ. 2524\n\n"
        "## 📌 สรุปผลการประเมินภาพรวม: [ระบุว่า ✅ สัญญานี้ถูกต้องตามกฎหมายและเป็นธรรมทุกประการ (ถูก) หรือ ❌ สัญญานี้ผิดกฎหมายและมีข้อตกลงไม่เป็นธรรม (ผิด)]\n\n"
        "### 📊 ตารางสรุปการประเมินความสอดคล้องทางกฎหมาย (Legal Compliance Evaluation Summary Table)\n"
        "สร้างตารางสรุป 4 คอลัมน์ดังนี้:\n"
        "| หัวข้อข้อตกลงในสัญญา | ผลการประเมิน | สาระสำคัญตาม พ.ร.บ. การเช่าที่ดินฯ 2524 | สิ่งที่ชาวนาควรทำ / สิทธิ์สู้เรื่อง |\n"
        "| :--- | :--- | :--- | :--- |\n"
        "กติกาสำคัญที่สุดเกี่ยวกับตาราง:\n"
        "- ผลการประเมินในตารางทุกข้อต้องสอดคล้องกับข้อเท็จจริงในสัญญาอย่างถูกต้อง 100% ห้ามขัดแย้งกับสรุปภาพรวมเด็ดขาด!\n"
        "- หากสัญญาฉบับนั้นระบุระยะเวลาเช่า 6 ปี ผลการประเมินของแถวระยะเวลาต้องเป็น '✅ ถูกต้องตามกฎหมาย'\n"
        "- หากสัญญาฉบับนั้นระบุว่าสิทธิ์ตกทอดถึงทายาท ผลการประเมินของแถวมรดกต้องเป็น '✅ ถูกต้องตามกฎหมาย'\n"
        "- หากสัญญาฉบับนั้นระบุว่าต้องค้างชำระ 2 ปีถึงจะบอกเลิกสัญญาได้ ผลการประเมินต้องเป็น '✅ ถูกต้องตามกฎหมาย'\n"
        "- หากข้อสัญญาใดขัดต่อกฎหมาย (เช่น เช่าสั้น 1-2 ปี หรือเลิกสัญญาเมื่อผู้เช่าตาย) ให้แสดง '❌ ขัดต่อกฎหมาย'\n\n"
        "## 🔍 1. รายละเอียดผลการตรวจสอบข้อกำหนดทางกฎหมาย\n"
        "สรุปวิเคราะห์ข้อสัญญาอย่างละเอียดและเข้าใจง่าย แยกเป็นข้อๆ\n\n"
        "## 🌊 2. การประเมินส่วนลดค่าเช่าจากภัยพิบัติ (มาตรา 43)\n"
        "นำข้อมูลภัยพิบัติและการคำนวณสิทธิ์ที่ได้รับมาแสดงในหัวข้อนี้\n\n"
        "## 📝 3. หนังสือยื่นสู้สิทธิ์ทางกฎหมายสำหรับเกษตรกร (พร้อมเซ็นยื่นเรื่อง)\n"
        "ร่างหนังสือโต้แย้งข้อสัญญาหรือหนังสือขอปรับลดค่าเช่าที่เป็นทางการเป็นภาษาไทยให้ชาวนานำไปใช้งานได้ทันที (หากสัญญถูกต้องทุกข้อ ให้ระบุว่าสัญญานี้ถูกต้องสมบูรณ์แล้ว ไม่จำเป็นต้องยื่นหนังสือโต้แย้งข้อสัญญา)\n\n"
        "## 💡 4. คำแนะนำเชิงรุกและการปกป้องสิทธิ์ของเกษตรกร\n"
        "ให้คำแนะนำสั้นๆ 4 ข้อเกี่ยวกับการทำกินและการรักษาสิทธิ์"
    ),
    tools=[get_legal_clauses],
)


# 3. Node: Compile final report and pass through
@node
def compile_final_report(ctx: Context, node_input: str):
    """Save the final report generated by LeaseAuditor and complete execution."""
    yield Event(message=node_input, output=node_input)


# Define the streamlined, ultra-fast root workflow graph
root_workflow = Workflow(
    name="thai_agri_lease_workflow",
    edges=[
        ("START", preprocess_contract),
        (preprocess_contract, lease_auditor_agent),
        (lease_auditor_agent, compile_final_report),
    ]
)

app = App(
    name="app",
    root_agent=root_workflow,
)

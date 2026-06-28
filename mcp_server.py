import os
import json
from mcp.server.fastmcp import FastMCP

# กำหนดเส้นทางฐานข้อมูลจำลองให้อ้างอิงแบบ Absolute
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LEGAL_CLAUSES_PATH = os.path.join(BASE_DIR, "database", "legal_clauses.json")

# สร้างอินสแตนซ์ FastMCP
mcp = FastMCP("ThaiAgriLeaseMCP")

@mcp.tool()
def get_legal_clauses() -> str:
    """Retrieve the complete list of Thai land lease compliance legal clauses under Act B.E. 2524 (พ.ร.บ. การเช่าที่ดินเพื่อเกษตรกรรม พ.ศ. 2524)."""
    try:
        with open(LEGAL_CLAUSES_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return json.dumps(data, ensure_ascii=False, indent=2)
    except Exception as e:
        return f"Error loading legal clauses: {str(e)}"

if __name__ == "__main__":
    mcp.run()

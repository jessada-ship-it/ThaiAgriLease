# 🌾 ThaiAgriLease: Ultra-Fast AI Legal Auditor & Disaster Relief Agent

**ThaiAgriLease** is an advanced Multi-Agent AI system developed using the **Google Agent Development Kit (ADK 2.0)** and **FastMCP (Model Context Protocol)**. Tailored specifically for smallholder Thai farmers with a 100% Thai web interface, it protects tenant farming rights and calculates statutory disaster rent relief under the **Agricultural Land Lease Act B.E. 2524 (พ.ร.บ. การเช่าที่ดินเพื่อเกษตรกรรม พ.ศ. 2524)**.

This project is submitted under the **Agents for Good** competition track.

---

## 🏆 SECTION 1: Capstone Project Evaluation Map

To help reviewers and judges easily inspect and grade the submission, the codebase is mapped to the main evaluation criteria as follows:

| Key Evaluation Concept | Implementation Details | Code Location |
| :--- | :--- | :--- |
| **1. Multi-Agent System (ADK 2.0)** | Configures a deterministic workflow graph featuring single-pass unified audit inference (`LeaseAuditor`) and zero-contradiction report compilation. | [app/agent.py](file:///c:/Users/Dell/Desktop/ProjectAgent/5_day_ai_agents/thai-agri-lease-agent/app/agent.py) |
| **2. Model Context Protocol (MCP)** | Exposes read-only JSON databases of legal codes and regional crop yields through FastMCP tools to prevent LLM hallucinations and reduce token costs. | [mcp_server.py](file:///c:/Users/Dell/Desktop/ProjectAgent/5_day_ai_agents/thai-agri-lease-agent/mcp_server.py) <br>Data: [database/](file:///c:/Users/Dell/Desktop/ProjectAgent/5_day_ai_agents/thai-agri-lease-agent/database/) |
| **3. Automated 3-Model Fallback** | Integrates an automatic fallback client. When API quotas hit a limit (Error 429), it automatically transitions: **Gemini 2.5 Flash ➔ Gemini 2.0 Flash ➔ Gemini 2.0 Flash Lite**. | [app/model_client.py](file:///c:/Users/Dell/Desktop/ProjectAgent/5_day_ai_agents/thai-agri-lease-agent/app/model_client.py) <br>[main.py](file:///c:/Users/Dell/Desktop/ProjectAgent/5_day_ai_agents/thai-agri-lease-agent/main.py) |
| **4. Security (PII Masking)** | Regular expressions automatically mask Thai Citizen IDs (13 digits) and Thai phone numbers locally before transmitting lease text to external APIs. | [app/security.py](file:///c:/Users/Dell/Desktop/ProjectAgent/5_day_ai_agents/thai-agri-lease-agent/app/security.py) |
| **5. High-Speed Disaster Math** | Section 43 mathematical formulas and crop yield lookups are computed deterministically in Python during preprocessing (0ms overhead), achieving an 8x-10x speedup. | [app/agent.py](file:///c:/Users/Dell/Desktop/ProjectAgent/5_day_ai_agents/thai-agri-lease-agent/app/agent.py#L27-L100) |
| **6. Full Legal & Advocacy Scope** | Audits compliance across Sections 26, 27, 43, 46, 53, and 36, generating formal, print-ready legal demand letters in proper Thai legal formatting. | [app/agent.py](file:///c:/Users/Dell/Desktop/ProjectAgent/5_day_ai_agents/thai-agri-lease-agent/app/agent.py) |

---

## 🏗️ SECTION 2: Agent Architecture Diagram

The system employs a high-speed deterministic workflow graph to guarantee robust compliance outputs and lightning-fast execution:

```mermaid
graph TD
    Start(["START"]) --> Preprocess["Python Preprocessing & PII Scrubbing"]
    Preprocess --> DisasterCalc["Deterministic Python Sec 43 Math Engine"]
    DisasterCalc --> LeaseAuditor["LeaseAuditor Core Agent"]
    
    subgraph Skills ["4 Modular Agent Skills (.agents/skills/)"]
        S1["1. document-preflight-validation"]
        S2["2. lease-legal-compliance-audit"]
        S3["3. disaster-rent-relief-calculation"]
        S4["4. farmers-rights-advocacy"]
    end
    
    Skills --> LeaseAuditor
    LeaseAuditor <--> FastMCP{"FastMCP Server"}
    FastMCP <--> DB[("Legal DB & Crop Yield DB")]
    
    LeaseAuditor --> CompileReport["Compile Synchronized Thai Report"]
    CompileReport --> End(["END"])
    
    style Start fill:#10b981,stroke:#fff,stroke-width:2px,color:#fff
    style End fill:#10b981,stroke:#fff,stroke-width:2px,color:#fff
    style LeaseAuditor fill:#8b5cf6,stroke:#fff,stroke-width:1px,color:#fff
    style FastMCP fill:#f59e0b,stroke:#fff,stroke-width:1px,color:#fff
    style Skills fill:#1e293b,stroke:#64748b,stroke-width:1px,color:#fff
```

---

## 📂 SECTION 3: Sample Test Documents

We have provided sample lease contracts in the [test_documents/](file:///c:/Users/Dell/Desktop/ProjectAgent/5_day_ai_agents/thai-agri-lease-agent/test_documents/) folder so you can test the PDF scanning and auditing functionality instantly:

1. **[compliant_lease_contract.pdf](file:///c:/Users/Dell/Desktop/ProjectAgent/5_day_ai_agents/thai-agri-lease-agent/test_documents/compliant_lease_contract.pdf)** & plain text **[.txt](file:///c:/Users/Dell/Desktop/ProjectAgent/5_day_ai_agents/thai-agri-lease-agent/test_documents/compliant_lease_contract.txt)**:
   - A fully compliant lease contract under B.E. 2524 (6-year length, inheritance rights permitted, 2-year arrears eviction terms).
2. **[violating_lease_contract.pdf](file:///c:/Users/Dell/Desktop/ProjectAgent/5_day_ai_agents/thai-agri-lease-agent/test_documents/violating_lease_contract.pdf)** & plain text **[.txt](file:///c:/Users/Dell/Desktop/ProjectAgent/5_day_ai_agents/thai-agri-lease-agent/test_documents/violating_lease_contract.txt)**:
   - An unfair lease contract containing severe violations (2-year length, terminates on tenant's death, 30 days default eviction).

---

## 📦 SECTION 4: Installation & Running Guide

This project is built and optimized to run with **uv** (Astral's fast Python project manager) to ensure seamless setup.

### 1. Prerequisites
- Python 3.11 or 3.12
- Install `uv`:
  - **Windows (PowerShell)**:
    ```powershell
    powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
    ```
  - **macOS / Linux**:
    ```bash
    curl -LsSf https://astral.sh/uv/install.sh | sh
    ```

### 2. Configure Environment Variables
1. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
2. Open `.env` and fill in your Gemini API key:
   ```ini
   GEMINI_API_KEY="your-api-key-here"
   ```

### 3. Sync Environment & Install Dependencies
Run the command below to install all dependencies and set up the virtual environment:
```bash
uv sync
```

### 4. Run Pytest Suite (TDD & Integration Validation)
Validate the entire professional-grade test suite (PII masking, MCP tools, 3-model fallback, and workflow integration):
```bash
uv run pytest tests/
```

### 5. Launch the Dashboard Portal
1. **Start the FastAPI Backend App**:
   ```bash
   uv run python main.py
   ```
   *The dashboard will be active at: [http://127.0.0.1:8000](http://127.0.0.1:8000)*
   
2. **Launch the MCP Server (Optional/Debugging)**:
   If you want to run or inspect the MCP server standalone:
   ```bash
   uv run python mcp_server.py
   ```

---

## 🔒 SECTION 5: STRIDE Threat Modeling

- **Spoofing**: Handled by secure, local environment storage of API credentials (`.env`).
- **Tampering**: Legal databases are read-only through the MCP tool scope, preventing database injection attacks.
- **Repudiation**: Generates step-by-step mathematical evidence of Section 43 relief for dispute resolution panels.
- **Information Disclosure**: Local regex sanitization blocks Thai Citizen IDs and phone numbers from being sent to external APIs.
- **Denial of Service**: The **Automated 3-Model Fallback Engine** maintains uptime even under heavy rate limits.

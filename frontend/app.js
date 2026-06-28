document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements
    const dropZone = document.getElementById('dropZone');
    const fileInput = document.getElementById('fileInput');
    const contractText = document.getElementById('contractText');
    const provinceSelect = document.getElementById('province');
    const cropSelect = document.getElementById('crop');
    const actualYieldInput = document.getElementById('actualYield');
    const standardRentInput = document.getElementById('standardRent');
    
    const btnLoadViolating = document.getElementById('btnLoadViolating');
    const btnLoadCompliant = document.getElementById('btnLoadCompliant');
    const btnAudit = document.getElementById('btnAudit');
    const btnPrint = document.getElementById('btnPrint');
    
    const resultCard = document.getElementById('resultCard');
    const emptyMessage = document.getElementById('emptyMessage');
    const loaderContainer = document.getElementById('loaderContainer');
    const resultsOutput = document.getElementById('resultsOutput');
    const reportContent = document.getElementById('reportContent');

    // สัญญาเช่าตัวอย่างภาษาไทย
    const mockViolatingContract = `หนังสือสัญญาเช่าที่นาเพื่อทำเกษตรกรรม

ทำที่ บ้านเลขที่ 99 หมู่ 3 ตำบลมะขามเตี้ย อำเภอเมือง จังหวัดสุพรรณบุรี
วันที่ 1 พฤษภาคม 2568

สัญญาฉบับนี้ทำขึ้นระหว่าง:
ผู้ให้เช่า: นายสมบัติ มั่งมี
ผู้เช่า: นายสมชาย ดีใจ ถือบัตรประจำตัวประชาชนเลขที่ 3-1204-56789-01-2 เบอร์โทรศัพท์ 081-234-5678

ทั้งสองฝ่ายตกลงทำสัญญากันดังมีข้อความต่อไปนี้:
ข้อ 1. ผู้ให้เช่าตกลงให้เช่า และผู้เช่าตกลงเช่าที่นาแปลงเลขที่โฉนด 4321 เนื้อที่ประมาณ 10 ไร่ ตั้งอยู่ตำบลหนองหญ้าไซ อำเภอหนองหญ้าไซ จังหวัดสุพรรณบุรี เพื่อใช้ในการทำนาปลูกข้าว
ข้อ 2. กำหนดระยะเวลาการเช่า: คู่สัญญากำหนดระยะเวลาเช่าไว้มีกำหนด 2 ปี นับตั้งแต่วันที่ 1 พฤษภาคม 2568 ถึงวันที่ 30 เมษายน 2570
ข้อ 3. อัตราค่าเช่า: ผู้เช่าตกลงชำระค่าเช่าให้แก่ผู้ให้เช่าในอัตราปีละ 5,000 บาท โดยจะนำมาชำระภายในเดือนธันวาคมของทุกปี
ข้อ 4. การบอกเลิกสัญญาเพราะผิดนัดชำระค่าเช่า: หากผู้เช่าค้างชำระค่าเช่าเกินกำหนดเวลานัดชำระเกินกว่า 30 วัน ผู้ให้เช่ามีสิทธิบอกเลิกสัญญาเช่าและขับไล่ผู้เช่าออกจากที่ดินได้ทันทีโดยไม่ต้องบอกกล่าวล่วงหน้า
ข้อ 5. การสิ้นสุดของสัญญาเมื่อผู้เช่าเสียชีวิต: หากผู้เช่าถึงแก่ความตายในระหว่างอายุสัญญานี้ ให้สัญญานี้สิ้นสุดลงทันที และห้ามไม่ให้ทายาทของผู้เช่าเข้ามาทำกินต่อ
ข้อ 6. การขายที่ดิน: หากผู้ให้เช่าตกลงขายที่ดินแปลงนี้ให้แก่บุคคลอื่นในระหว่างอายุสัญญา ผู้ให้เช่ามีสิทธิบอกเลิกสัญญาได้ทันทีและสามารถขายที่ดินได้โดยไม่ต้องแจ้งสิทธิ์การซื้อให้แก่ผู้เช่าทราบ`;

    const mockCompliantContract = `หนังสือสัญญาเช่าที่นาเพื่อประกอบเกษตรกรรม

ทำที่ บ้านเลขที่ 11/2 หมู่ 1 ตำบลหนองยาง อำเภอเฉลิมพระเกียรติ จังหวัดนครราชสีมา
วันที่ 1 มิถุนายน 2568

สัญญาฉบับนี้ทำขึ้นระหว่าง:
ผู้ให้เช่า: นางสมศรี รักษ์ดี
ผู้เช่า: นายรักชาติ มีกิน

ทั้งสองฝ่ายตกลงทำสัญญากันดังมีข้อความต่อไปนี้:
ข้อ 1. ผู้ให้เช่าตกลงให้เช่า และผู้เช่าตกลงเช่าที่ดินทำนาปลูกข้าวแปลงเลขที่โฉนด 9876 เนื้อที่ประมาณ 15 ไร่ ตั้งอยู่ตำบลหนองยาง อำเภอเฉลิมพระเกียรติ จังหวัดนครราชสีมา
ข้อ 2. ระยะเวลาเช่า: คู่สัญญากำหนดระยะเวลาเช่าไว้มีกำหนด 6 ปี นับตั้งแต่วันที่ 1 มิถุนายน 2568 ถึงวันที่ 31 พฤษภาคม 2574 ตามที่กฎหมาย พ.ร.บ. การเช่าที่ดินเพื่อเกษตรกรรม พ.ศ. 2524 กำหนดไว้เป็นขั้นต่ำ
ข้อ 3. อัตราค่าเช่าและการปรับลดตามภัยพิบัติ: ผู้เช่าตกลงชำระค่าเช่าให้แก่ผู้ให้เช่าในอัตราปีละ 4,000 บาท โดยในกรณีที่ประสบภัยพิบัติทางธรรมชาติจะมีการปรับลดค่าเช่าตามสัดส่วนความเสียหายของผลผลิตข้าวตามกฎหมายมาตรา 43
ข้อ 4. การบอกเลิกสัญญาเช่าเนื่องจากค้างชำระค่าเช่า: หากผู้เช่าค้างชำระค่าเช่าติดต่อกันเต็มเป็นเวลาสองปี ผู้ให้เช่าจึงจะมีสิทธิบอกเลิกสัญญาเช่าและขับไล่ผู้เช่าตามมาตรา 46
ข้อ 5. การตกทอดทางมรดกเมื่อผู้เช่าเสียชีวิต: หากผู้เช่าถึงแก่ความตายในระหว่างอายุสัญญานี้ สัญญาเช่าที่นายังคงมีผลบังคับต่อไป โดยสิทธิและหน้าที่ตามสัญญานี้จะตกทอดเป็นมรดกแก่ทายาทของผู้เช่าทันทีตามมาตรา 27
ข้อ 6. สิทธิการเสนอซื้อที่ดินรายแรก: ในกรณีที่ผู้ให้เช่ามีความประสงค์จะขายที่นาแปลงนี้ ผู้ให้เช่าจะต้องแจ้งความประสงค์ดังกล่าวพร้อมข้อเสนอขายแก่ผู้เช่าเป็นหนังสือล่วงหน้าไม่น้อยกว่า 30 วัน เพื่อให้สิทธิผู้เช่าซื้อที่นาแปลงนี้เป็นรายแรกตามมาตรา 53`;

    // โหลดข้อมูลตัวอย่าง
    btnLoadViolating.addEventListener('click', () => {
        hideUploadError();
        contractText.value = mockViolatingContract;
        provinceSelect.value = "Suphan Buri";
        cropSelect.value = "rice";
        actualYieldInput.value = "200"; // เสียหายหนัก
        standardRentInput.value = "5000";
    });

    btnLoadCompliant.addEventListener('click', () => {
        hideUploadError();
        contractText.value = mockCompliantContract;
        provinceSelect.value = "Nakhon Ratchasima";
        cropSelect.value = "rice";
        actualYieldInput.value = "380"; // เสียหายน้อยกว่าเกณฑ์
        standardRentInput.value = "4000";
    });

    // การลากวางไฟล์
    dropZone.addEventListener('click', () => fileInput.click());

    dropZone.addEventListener('dragover', (e) => {
        e.preventDefault();
        dropZone.classList.add('dragover');
    });

    dropZone.addEventListener('dragleave', () => {
        dropZone.classList.remove('dragover');
    });

    dropZone.addEventListener('drop', (e) => {
        e.preventDefault();
        dropZone.classList.remove('dragover');
        const file = e.dataTransfer.files[0];
        handleLoadedFile(file);
    });

    fileInput.addEventListener('change', (e) => {
        const file = e.target.files[0];
        handleLoadedFile(file);
    });

    function showUploadError(message) {
        const errBanner = document.getElementById('uploadErrorBanner');
        const errMsg = document.getElementById('uploadErrorMessage');
        if (errBanner && errMsg) {
            errMsg.textContent = message;
            errBanner.classList.remove('hidden');
        }
    }

    function hideUploadError() {
        const errBanner = document.getElementById('uploadErrorBanner');
        if (errBanner) {
            errBanner.classList.add('hidden');
        }
    }

    function handleLoadedFile(file) {
        if (!file) return;
        hideUploadError();
        
        const fileName = file.name.toLowerCase();
        const fileType = file.type;
        
        if (fileName.endsWith('.txt') || fileName.endsWith('.md')) {
            const reader = new FileReader();
            reader.onload = (e) => {
                contractText.value = e.target.result;
            };
            reader.readAsText(file);
        } else if (fileName.endsWith('.pdf') || fileType.startsWith('image/')) {
            const typeLabel = fileName.endsWith('.pdf') ? "ไฟล์ PDF" : "ไฟล์รูปภาพ";
            contractText.value = `กำลังดึงข้อความจาก ${typeLabel}... โปรดรอสักครู่`;
            contractText.disabled = true;
            btnAudit.disabled = true;
            
            const formData = new FormData();
            formData.append('file', file);
            
            fetch('/api/extract-text', {
                method: 'POST',
                body: formData
            })
            .then(response => {
                if (!response.ok) {
                    return response.json().then(err => {
                        throw new Error(err.detail || "ไม่สามารถดึงข้อความจากไฟล์นี้ได้");
                    });
                }
                return response.json();
            })
            .then(data => {
                contractText.value = data.text || "";
                if (data.province) provinceSelect.value = data.province;
                if (data.crop) cropSelect.value = data.crop;
                if (data.actual_yield_kg_per_rai !== null && data.actual_yield_kg_per_rai !== undefined) {
                    actualYieldInput.value = data.actual_yield_kg_per_rai;
                }
                if (data.standard_rent !== null && data.standard_rent !== undefined) {
                    standardRentInput.value = data.standard_rent;
                }
            })
            .catch(error => {
                console.error(error);
                showUploadError(error.message);
                contractText.value = "";
                alert("เกิดข้อผิดพลาด: " + error.message);
            })
            .finally(() => {
                contractText.disabled = false;
                btnAudit.disabled = false;
            });
        } else {
            alert("โปรดอัปโหลดเฉพาะไฟล์ .pdf, .txt, .md หรือรูปภาพเท่านั้น");
        }
    }

    // Markdown Parser สำหรับแสดงผลลัพธ์
    function parseMarkdown(md) {
        if (!md) return "";

        let html = md.replace(/\r\n/g, '\n').replace(/\r/g, '\n');

        // Headers
        html = html.replace(/^# (.*$)/gim, '<h1>$1</h1>');
        html = html.replace(/^## (.*$)/gim, '<h2>$1</h2>');
        html = html.replace(/^### (.*$)/gim, '<h3>$1</h3>');

        // Bold
        html = html.replace(/\*\*(.*?)\*\*/gim, '<strong>$1</strong>');

        // Lists
        html = html.replace(/^\s*\-\s*(.*$)/gim, '<li>$1</li>');
        html = html.replace(/(<li>.*?<\/li>)+/g, '<ul>$&</ul>');

        // Inline Code
        html = html.replace(/`(.*?)`/g, '<code>$1</code>');

        // Tables parsing
        const lines = html.split('\n');
        let inTable = false;
        let tableRows = [];
        let tableHeader = true;

        for (let i = 0; i < lines.length; i++) {
            const line = lines[i] ? lines[i].trim() : "";
            
            if (line.match(/^[\s\-+:|]*$/) && line !== "") {
                lines[i] = null;
                continue;
            }
            
            if (line.startsWith('|') && line.endsWith('|')) {
                inTable = true;
                const cells = line.split('|')
                                  .slice(1, -1)
                                  .map(c => c.trim());
                
                if (cells.every(cell => cell.match(/^[:\s-]*$/))) {
                    lines[i] = null;
                    continue;
                }

                let rowHtml = "";
                if (tableHeader) {
                    rowHtml = cells.map(cell => `<th>${cell}</th>`).join('');
                    tableRows.push(`<tr>${rowHtml}</tr>`);
                    tableHeader = false;
                } else {
                    rowHtml = cells.map(cell => {
                        const cleanText = cell.replace(/<[^>]*>/g, '').trim();
                        
                        // ปรับแต่ง Severity Pill ให้เป็นภาษาไทยล้วน
                        if (cleanText.includes('ละเมิดร้ายแรง') || cleanText.includes('Critical Violation')) {
                            return `<td><span style="color: #ef4444; font-weight: bold; background: rgba(239, 68, 68, 0.15); padding: 2px 8px; border-radius: 4px; display: inline-block;">ละเมิดร้ายแรง</span></td>`;
                        } else if (cleanText.includes('ข้อตกลงไม่เป็นธรรม') || cleanText.includes('Unfair Clause')) {
                            return `<td><span style="color: #f59e0b; font-weight: bold; background: rgba(245, 158, 11, 0.15); padding: 2px 8px; border-radius: 4px; display: inline-block;">ข้อตกลงไม่เป็นธรรม</span></td>`;
                        } else if (cleanText.includes('ข้อควรระวัง') || cleanText.includes('Cautionary Warning') || cleanText.includes('Warning')) {
                            return `<td><span style="color: #3b82f6; font-weight: bold; background: rgba(59, 130, 246, 0.15); padding: 2px 8px; border-radius: 4px; display: inline-block;">ข้อควรระวัง</span></td>`;
                        }
                        return `<td>${cell}</td>`;
                    }).join('');
                    tableRows.push(`<tr>${rowHtml}</tr>`);
                }
                lines[i] = null;
            } else if (inTable) {
                const tableHtml = `<table>${tableRows.join('')}</table>`;
                lines[i] = tableHtml + '\n' + lines[i];
                inTable = false;
                tableRows = [];
                tableHeader = true;
            }
        }

        if (inTable && tableRows.length > 0) {
            const tableHtml = `<table>${tableRows.join('')}</table>`;
            lines.push(tableHtml);
        }
        
        html = lines.filter(l => l !== null).join('\n');
        html = html.replace(/\n\n/g, '<br><br>');
        html = html.replace(/<br>\s*<ul>/g, '<ul>');
        html = html.replace(/<\/ul>\s*<br>/g, '</ul>');

        return html;
    }

    // สั่งพิมพ์รายงาน
    btnPrint.addEventListener('click', () => {
        const printWindow = window.open('', '_blank');
        printWindow.document.write(`
            <html>
            <head>
                <title>รายงานการตรวจสอบสัญญา - ThaiAgriLease</title>
                <style>
                    body { font-family: 'Sarabun', sans-serif; padding: 40px; color: #111; line-height: 1.6; }
                    h1 { font-size: 24px; border-bottom: 2px solid #10b981; padding-bottom: 10px; }
                    h2 { font-size: 18px; margin-top: 30px; color: #059669; }
                    table { width: 100%; border-collapse: collapse; margin: 20px 0; }
                    th, td { border: 1px solid #ddd; padding: 10px; text-align: left; font-size: 14px; }
                    th { background-color: #f5f5f5; }
                    ul { padding-left: 20px; }
                </style>
            </head>
            <body>
                ${reportContent.innerHTML}
                <script>
                    window.onload = function() { window.print(); }
                <\/script>
            </body>
            </html>
        `);
        printWindow.document.close();
    });

    // ปุ่มส่งวิเคราะห์
    btnAudit.addEventListener('click', async () => {
        const text = contractText.value.trim();
        if (!text) {
            alert("กรุณากรอกข้อความสัญญาเช่าหรือโหลดตัวอย่างก่อนทำการวิเคราะห์");
            return;
        }

        emptyMessage.classList.add('hidden');
        resultsOutput.classList.add('hidden');
        loaderContainer.classList.remove('hidden');
        resultCard.classList.remove('empty-state');
        
        btnAudit.disabled = true;

        const payload = {
            contract_text: text,
            province: provinceSelect.value || null,
            crop: cropSelect.value || null,
            actual_yield_kg_per_rai: actualYieldInput.value ? parseFloat(actualYieldInput.value) : null,
            standard_rent: standardRentInput.value ? parseFloat(standardRentInput.value) : 0
        };

        try {
            const response = await fetch('/api/audit', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(payload)
            });

            if (!response.ok) {
                const errData = await response.json().catch(() => ({}));
                throw new Error(errData.detail || "เกิดข้อผิดพลาดจากฝั่งเซิร์ฟเวอร์");
            }

            const data = await response.json();
            
            // แสดงผลลัพธ์
            const parsedHtml = parseMarkdown(data.report);
            reportContent.innerHTML = parsedHtml;

            loaderContainer.classList.add('hidden');
            resultsOutput.classList.remove('hidden');
        } catch (error) {
            console.error(error);
            
            // จับเคส API KEY Token หมดเพื่อแสดงข้อความแจ้งเตือนเด่นชัด
            const errTitle = error.message.includes("API KEY Token หมดแล้ว") ? "API Key โควตาเต็มแล้ว" : "การวิเคราะห์ล้มเหลว";
            const errMsgDetail = error.message.includes("API KEY Token หมดแล้ว") 
                ? "โควตา API Key ของระบบเต็มหมดแล้วครบทั้ง 3 โมเดล โปรดลองใหม่อีกครั้งในภายหลัง" 
                : error.message;

            reportContent.innerHTML = `
                <div style="background: rgba(239, 68, 68, 0.08); border: 2px solid rgba(239, 68, 68, 0.3); border-radius: 16px; padding: 30px; text-align: center; color: #ef4444;">
                    <i class="fa-solid fa-triangle-exclamation" style="font-size: 3.5rem; margin-bottom: 1.25rem;"></i>
                    <h3 style="font-size: 1.35rem; color: #fff; margin-bottom: 0.5rem;">${errTitle}</h3>
                    <p style="color: rgba(255, 255, 255, 0.75); font-size: 0.95rem; line-height: 1.5; max-width: 500px; margin: 0 auto;">${errMsgDetail}</p>
                </div>
            `;
            loaderContainer.classList.add('hidden');
            resultsOutput.classList.remove('hidden');
        } finally {
            btnAudit.disabled = false;
        }
    });
});

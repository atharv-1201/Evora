# RMMM (Risk Mitigation, Monitoring, and Management) Plan

**Project:** Smart Campus Club Event Management System  
**Prepared By:**   Shashank Singh, Atharv Sanjiv Dwivedi, Anushka Banerjee
**Date:** 20/04/2026  

---

## 1. Sorted Risk Table

*(Risks are sorted in descending order based on the probability of occurrence)*

| Risk ID | Risk Description | Risk Category | Probability | Impact | RMMM Strategy |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **1** | Club Leads submitting highly irregular, handwritten, or unstructured proposal documents that break the Phase 1 AI Document Synthesis pipeline. | CU | 70% | 2 (Critical) | Enforce strict UI file format guidelines, implement pre-processing checks, and maintain a manual fallback route for the Coordinator. |
| **2** | Gemini API OCR hallucinating or failing to accurately parse complex vendor receipts during the Phase 3B Reimbursement ingestion. | TE | 60% | 2 (Critical) | Implement LLM confidence scoring, use structured JSON outputs strictly, and route low-confidence parses to the HoD "Smart Grid" for manual review. |
| **3** | Supabase storage bucket limitations being exceeded rapidly due to uncompressed or overly large PDF/image uploads by users. | PS | 50% | 3 (Marginal) | Implement strict 5MB file upload limits on the Next.js frontend and utilize a background compression script before pushing to the `event_files` bucket. |
| **4** | Row-Level Security (RLS) misconfigurations leading to unauthorized data access (e.g., a Club Lead viewing another club's historical budget data). | DE | 40% | 1 (Catastrophic) | Conduct rigorous, automated unit testing of Supabase RLS policies using dummy accounts for each user role before production deployment. |
| **5** | Development team lacking sufficient experience in advanced Prompt Engineering, leading to poor formatting in the Phase 2 GenAI Master Report. | ST | 30% | 3 (Marginal) | Standardize all prompts using strict "System Instructions," enforce JSON/Markdown output schemas, and peer-review all AI interaction code. |

---

## 2. Risk Information Sheets (RIS)

### Risk Information Sheet (RIS) for Risk ID: 1
* **Date:** 20/04/2026
* **Probability:** 70%
* **Impact:** 2 (Critical)
* **Assigned To:** Frontend Lead Developer
* **Originator:** Risk Management Team

**Description:**  
Club Leads submitting highly irregular, handwritten, or unstructured proposal documents that break the Phase 1 AI Document Synthesis pipeline.

**Refinement & Context:**
* **Sub-condition 1:** Students bypass digital templates and upload scanned images of poorly handwritten proposals.
* **Sub-condition 2:** PDF parsers (`pypdf`) fail to extract readable text, feeding garbage data to Gemini-3.1 Pro.
* **Sub-condition 3:** The AI generates an incomplete or hallucinated Executive Summary, frustrating the Faculty Coordinator.

**Mitigation & Monitoring Strategies:**  
Provide downloadable, standardized Word/Doc templates on the frontend. Monitor the length and quality of extracted text before sending it to the Gemini API. Add UI tooltips warning against handwritten uploads.

**Contingency Plan and Management:**  
If the AI synthesis fails or returns an error, gracefully degrade the UI to show the raw PDF to the Coordinator and prompt them to manually enter the `coordinator_feedback` and reject the document (`REVISION_REQUESTED`).

**Trigger:** The extracted text from the uploaded PDF contains fewer than 50 readable words or API returns an unstructured output error.  
**Status:** UI constraints and validation logic planned for Next.js frontend implementation.

---

### Risk Information Sheet (RIS) for Risk ID: 2
* **Date:** 20/04/2026
* **Probability:** 60%
* **Impact:** 2 (Critical)
* **Assigned To:** Backend API Architect
* **Originator:** Risk Management Team

**Description:**  
Gemini API OCR hallucinating or failing to accurately parse complex vendor receipts during the Phase 3B Reimbursement ingestion.

**Refinement & Context:**
* **Sub-condition 1:** Vendor receipts are crumpled, faded, or photographed in low light.
* **Sub-condition 2:** The AI misreads tax totals, leading to incorrect payout requests.

**Mitigation & Monitoring Strategies:**  
Force Gemini to output data using a strict JSON schema. Monitor the API response for missing key-value pairs (e.g., missing `vendor_name` or `total_amount`).

**Contingency Plan and Management:**  
Flag the receipt in the Supabase database with `requires_manual_review = true`. Route the receipt to the Phase 3B "Smart Grid UI" so the Admin can manually type in the correct values by looking at the image side-by-side.

**Trigger:** Gemini returns a JSON parsing error, or the `actual_expense_total` vastly exceeds the `proposed_budget_total`.  
**Status:** AI confidence-scoring and manual fallback grid are currently integrated into the Phase 3B blueprint.

---

### Risk Information Sheet (RIS) for Risk ID: 3
* **Date:** 20/04/2026
* **Probability:** 50%
* **Impact:** 3 (Marginal)
* **Assigned To:** Cloud Infrastructure Admin
* **Originator:** Risk Management Team

**Description:**  
Supabase storage bucket limitations being exceeded rapidly due to uncompressed or overly large PDF/image uploads by users.

**Refinement & Context:**
* **Sub-condition 1:** Club leads upload high-resolution poster images (50MB+) instead of compressed PDFs.
* **Sub-condition 2:** Cloud storage billing spikes unexpectedly.

**Mitigation & Monitoring Strategies:**  
Monitor Supabase storage dashboard weekly. Implement strict client-side validation using Next.js to block files over 5MB.

**Contingency Plan and Management:**  
Implement a cron-job script to routinely archive or compress older event documents that have already reached the `REIMBURSED_CLOSED` state.

**Trigger:** A user attempts to upload a file > 5MB, or storage hits 80% of the free-tier limit.  
**Status:** Backend RLS storage policies implemented; frontend validation pending.

---

### Risk Information Sheet (RIS) for Risk ID: 4
* **Date:** 20/04/2026
* **Probability:** 40%
* **Impact:** 1 (Catastrophic)
* **Assigned To:** Database Architect (Atharv)
* **Originator:** Risk Management Team

**Description:**  
Row-Level Security (RLS) misconfigurations leading to unauthorized data access.

**Refinement & Context:**
* **Sub-condition 1:** An RLS policy is written too broadly, bypassing the `department_id` check.
* **Sub-condition 2:** A student Club Lead accesses the `event_budgets` table and views the financial data of other clubs.

**Mitigation & Monitoring Strategies:**  
Adopt a "deny all by default" approach in PostgreSQL. Bind all table access directly to `auth.uid()` and the `profiles` mapping table.

**Contingency Plan and Management:**  
If a leak is detected, immediately revoke the public API key, rewrite the SQL RLS policies via the Supabase Dashboard, and audit database access logs.

**Trigger:** A bug report from a user seeing data they shouldn't, or a failed automated security unit test.  
**Status:** Initial SQL RLS policies deployed; rigorous testing phase ongoing.

---

### Risk Information Sheet (RIS) for Risk ID: 5
* **Date:** 20/04/2026
* **Probability:** 30%
* **Impact:** 3 (Marginal)
* **Assigned To:** AI Integration Lead
* **Originator:** Risk Management Team

**Description:**  
Development team lacking sufficient experience in advanced Prompt Engineering, leading to poor formatting in the Phase 2 GenAI Master Report.

**Refinement & Context:**
* **Sub-condition 1:** The Gemini-2.5 Pro model ignores formatting instructions and outputs unstructured text instead of Markdown.
* **Sub-condition 2:** The `xhtml2pdf` library fails to compile the PDF because of bad HTML/Markdown syntax from the LLM.

**Mitigation & Monitoring Strategies:**  
Maintain a centralized "Master-Prompt Library." Explicitly inject few-shot examples into the system instructions to guide the AI's output format.

**Contingency Plan and Management:**  
Hardcode the report formatting in Python and only use the AI to generate the paragraph text, bypassing AI-driven layout generation entirely.

**Trigger:** The `POST /api/v1/department/generate-report` endpoint throws an HTML-to-PDF compilation error.  
**Status:** System instructions are highly constrained and actively monitored.

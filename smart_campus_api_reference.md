# Smart Campus AI Microservice: Complete API Architecture

The Smart Campus backend is a state-driven, heavily orchestrated microservice that seamlessly guides student event requests from raw document initiation all the way to final automated financial payouts. The entire pipeline is augmented by Google Gemini, ensuring intelligent parsing, dynamic PDF generation, and strict multimodal auditing.

Below is the complete reference of the API ecosystem we have built, organized chronologically by the Event Lifecycle phases.

---

## Phase 1: AI Document Synthesis
**Responsible for taking raw, unstructured club proposals and structuring them into database-ready records.**

### 1. Synthesize Proposal
* **Endpoint:** `POST /api/v1/events/synthesize-proposal`
* **Triggered By:** Club Leads
* **Action:** 
  - Accepts messy, raw text (or OCR text) proposals.
  - Uses Gemini-2.5-Pro to extract structured data (Event Title, Dates, Venue, Requested Funds).
  - Initializes the event in the database with a state of `PENDING_COORDINATOR`.
  - Creates the foundational entry in the `event_budgets` table.

---

## Phase 2: Hierarchical Arbitration & Conflict Engine
**Responsible for conflict detection and ensuring departmental and organizational alignment.**

### 2. Coordinator Review & Conflict Check
* **Endpoint:** `POST /api/v1/coordinator/review`
* **Triggered By:** Faculty Coordinators
* **Action:**
  - The Coordinator reviews the synthesized AI proposal.
  - Automatically triggers the **Conflict Engine** to scan the database for competing events on the same dates or at the same venues.
  - If approved, transitions the event to `PENDING_DEPARTMENT` and flags any detected venue overlaps for the HoD to arbitrate.

### 3. Head of Department (HoD) Arbitration
* **Endpoint:** `POST /api/v1/department/review`
* **Triggered By:** Department Heads (HoDs)
* **Action:**
  - The HoD reviews the event details alongside the Coordinator's feedback and any venue conflict red flags.
  - Approves (`DEPARTMENT_APPROVED`) or pushes back for changes (`REVISION_REQUESTED`).
  - Ensures strict departmental security boundaries using Supabase Row-Level Security (RLS).

### 4. Strategic Report Generation
* **Endpoint:** `GET /api/v1/department/generate-report`
* **Triggered By:** Department Heads (HoDs)
* **Action:**
  - Aggregates all approved events for a specific department.
  - Uses Gemini to synthesize a multi-page, executive Markdown strategy report.
  - Uses `xhtml2pdf` to dynamically convert the report into a beautifully formatted PDF.
  - Stores the PDF immutably in the Supabase `event_files` bucket.

---

## Phase 3A: Pre-Event Budget & Executive Action
**Responsible for financial gatekeeping and generating official university grants.**

### 5. Admin Queue Routing
* **Endpoint:** `GET /api/v1/admin/queue`
* **Triggered By:** College Administration (Finance / Campus Life)
* **Action:**
  - Fetches all `DEPARTMENT_APPROVED` events.
  - Dynamically splits them into two lanes:
    - **Fast-Track:** Events asking for ≤ 20,000 INR from clubs with a reliability score ≥ 8.0.
    - **Executive Audit:** Everything else requiring strict negotiation.

### 6. Admin Final Review & Certificate Engine
* **Endpoint:** `POST /api/v1/admin/review`
* **Triggered By:** College Administration
* **Action:**
  - Sets the `approved_budget_total` overriding the original requested amount if necessary.
  - Transitions the event state to `APPROVED_READY`.
  - **Triggers the Certificate Engine:** Uses Gemini to draft a formal "SRM University Authorization Grant" in Markdown, converts it to PDF, and locks it into the secure `certificates/` bucket directory.

---

## Phase 3B & 3C: Post-Event Reimbursement & Variance Auditing
**Responsible for processing physical receipts and completely automating the accounting closure.**

### 7. Multimodal OCR Receipt Ingestion
* **Endpoint:** `POST /api/v1/reimbursement/upload-receipt`
* **Triggered By:** Club Leads (Post-Event)
* **Action:**
  - **The Sealed Book Guardrail:** Immediately rejects uploads with a `403 Forbidden` if the event is already closed out by Finance.
  - Ingests raw images (JPEGs, PNGs) of physical receipts.
  - Invokes Gemini-2.5-Pro Vision in native JSON Mode to parse the total amount, vendor name, and line items.
  - Stores the structured data into the `receipts` table and the raw image into the Supabase bucket for auditing.

### 8. The Variance Engine
* **Endpoint:** `POST /api/v1/reimbursement/calculate-variance`
* **Triggered By:** Automated system trigger / Finance Reviewers
* **Action:**
  - Sums all digitized receipts for a specific event.
  - Compares the total spent against the official `approved_budget_total`.
  - **Over Budget:** Flags receipts, restricts event state, and penalizes the club's `historical_reliability_score` (-1.5 points).
  - **Under/On Budget:** Auto-clears receipts, routes the event to `REIMBURSEMENT_PENDING` for payout, and permanently rewards the club's score (+0.5 points).

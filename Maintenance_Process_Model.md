# Maintenance Process Model

**Project Title:** Smart Campus Club Event Management System  
**Team Members:** Shashank Singh, Atharv Sanjiv Dwivedi, Anushka Banerjee 

---

## Suitable Maintenance Process Model:
**Iterative Enhancement Model**

## Justification:
The Iterative Enhancement Model is the optimal maintenance choice for the Smart Campus platform due to its heavily phased, AI-integrated, and cloud-native architecture.

### 1. Phased Architecture Alignment
The system was purposefully designed in distinct, isolated phases:
* **Phase 1:** Initiation & Proposal Synthesis
* **Phase 2:** Conflict Resolution & Master Reporting
* **Phase 3:** Financial & Reimbursement Automation

This modularity allows the maintenance team to analyze, enhance, and deploy updates to one specific sub-system (e.g., upgrading the Smart Conflict Engine to detect secondary overlaps) without disrupting the entire platform.

### 2. AI Evolution
The platform heavily relies on external Large Language Models (Gemini-3.1 Pro and Gemini-2.5 Pro). As Google updates these models and introduces new capabilities, the system’s backend prompts, context windows, and OCR parsing logic will require iterative tuning and enhancement to maintain accuracy. The Iterative Enhancement model naturally supports returning to the analysis phase to refine AI integration loops securely over time.

### 3. Feedback-Driven State Machine Updates
The platform utilizes a complex 13-state relational state machine (from `DRAFT` to `REIMBURSED_CLOSED`). As the university administration actively uses the product, they will inevitably request new approval routing paths (e.g., adding an explicit "Finance Team" or "Registrar" node). The iterative model allows us to inject these new states, update the UI dashboards appropriately, and release incremental versions without having to rebuild or paralyze the entire sequence logic from scratch.

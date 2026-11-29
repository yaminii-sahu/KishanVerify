<p align="center">
  <img src="frontend/src/assets/brand/logo-tile.png" alt="KisanVerify Official Logo" width="160" style="border-radius: 36px; box-shadow: 0 8px 24px rgba(0,0,0,0.12);" />
</p>

# KisanVerify (किसानवेरीफाई)

> **"Every rupee. Every benefit. Verified."**  
> *Agricultural Financial Transparency & Policy Simplification Platform*

KisanVerify is a farmer-first agricultural financial transparency platform that makes financial records, government subsidies, and bank reconciliations clear, verifiable, and actionable. It empowers Indian farmers to audit their Kisan Credit Card (KCC) loans, Minimum Support Price (MSP) grain sales, crop insurance payouts (PMFBY), and direct benefit transfers (PM-KISAN).

By comparing sanctioned vs. disbursed funds and expected vs. actual market payouts, KisanVerify deterministically flags records that may need institutional review, explains discrepancies in plain conversational Hindi and English without accusatory rhetoric, enables voice interactions for low-literacy users, and provides administrative oversight tools for banks and agricultural officials.

---

## 📱 Responsive Multi-Device Architecture (Mobile, Tablet & Desktop)

KisanVerify is engineered with a **single unified codebase** that adapts dynamically across phones, tablets, laptops, and desktops, implementing two precise visual designs:

- **Desktop & Tablet Reference (Image A)**: Comprehensive web dashboard with a 240px fixed forest-green navigation sidebar, top greeting header, 4-column executive metric cards, side-by-side verification forms, and interactive reconciliation tables.
- **Mobile Phone Reference (Image B)**: 10 dedicated mobile screens featuring a dark forest header band, 5-tab fixed bottom navigation bar, 2×2 touch action tiles, stacked discrepancy audit cards, and bottom-sheet review dialogs.

```
+----------------------------------------------------------------------------------------------------+
|                                    BREAKPOINT ARCHITECTURE                                         |
+------------------------------+-------------------------------------+-------------------------------+
|  Phones (< 768px)            |  Tablets (768px - 1023px)           |  Desktops (>= 1024px)         |
|  Image B Reference           |  Adaptive Bridge                    |  Image A Reference            |
+------------------------------+-------------------------------------+-------------------------------+
| - Dark forest top band       | - Collapsible sidebar / top bar     | - Fixed 240px forest sidebar  |
| - Fixed 5-tab bottom bar     | - 2-column grid forms               | - Top bar with farmer profile |
| - 2x2 grid action tiles      | - 2x2 stat cards                    | - 4-column metric cards       |
| - Stacked review cards       | - Responsive data tables            | - 2-column verify (7/5 split) |
| - Bottom-sheet modals        | - Centered modal dialogs            | - Full reconciliation tables  |
| - 44px+ touch targets        | - Dual-column layout                | - Comprehensive analytics     |
| - Zero horizontal scroll     | - Zero horizontal scroll            | - Zero horizontal scroll      |
+------------------------------+-------------------------------------+-------------------------------+
```

### Shared Design Tokens

All screens share an exact tokenized palette sampled directly from the design mockups:

| Token | Hex Value | Purpose |
| :--- | :--- | :--- |
| **Forest** | `#4A6538` | Headers, desktop sidebar, splash screens, leading accents |
| **Olive** | `#5B7A47` | Primary buttons, active tabs, interactive links |
| **Tint** | `#E4EBD6` | Icon boxes, pill backgrounds, illustration accents |
| **Cream** | `#F7F5EC` | Application background |
| **Card Surface** | `#FDFCF8` | Cards and panels with 1px `#E8E5DA` border & soft shadow |
| **Charcoal** | `#1F2A1B` | Headings, primary text |
| **Muted** | `#6B7565` | Subtitles, labels, secondary text |
| **Status: Eligible** | `#EBF2DE` / `#335C24` | Approved, verified, eligible records |
| **Status: Review** | `#FDF0E2` / `#8C531E` | Under review, possibly eligible, pending |
| **Status: Discrepancy** | `#FCEAE4` / `#B83227` | Needs review, discrepancy detected |
| **Saffron Accent** | `#FE900A` (`#F7941D`) | Sampled from logo arc for micro-accents and active highlights |

### PWA & Native-Like Experience
- **Web App Manifest**: Full `manifest.webmanifest` with standalone display mode.
- **Custom SVG App Icon**: High-contrast seedling leaf logo.
- **Safe Area Insets**: `env(safe-area-inset-bottom)` support on mobile bottom navigation.
- **Typography**: Inter / Plus Jakarta Sans combined with Noto Sans Devanagari for clean bilingual Hindi rendering.

---

## 🏛️ Government-Portal-Style Responsive Footer & Transparency Framework

KisanVerify features an accessible, government-portal-style footer adhering to rural design tokens (`#4A6538` dark olive background, `#FF9933` saffron accent line, `#F7F5EC` cream typography):

<p align="center">
  <img src="docs/screenshots/footer-1440px.png" alt="KisanVerify Government-Style Responsive Footer (Desktop View)" width="850" style="border-radius: 12px; box-shadow: 0 4px 20px rgba(0,0,0,0.15);" />
</p>

### Responsive Multi-Viewport Adaptations
- **Desktop (1440px & 1024px)**: 4-column structured grid (Brand, Quick Links, Information & Support, Verified Official Government Links) with inline help strip, prototype legal disclaimer, and bottom bar.
- **Tablet (768px)**: 2×2 grid layout with accessible touch-friendly spacing and clear navigation grouping.
- **Mobile Phones (360px)**: Collapsible accordion sections for links with dedicated `pb-24` padding ensuring zero overlap with the fixed 5-tab mobile bottom bar.

<p align="center">
  <img src="docs/screenshots/footer-768px.png" alt="Tablet Footer View (768px)" width="48%" style="border-radius: 8px; margin-right: 2%;" />
  <img src="docs/screenshots/footer-360px.png" alt="Mobile Accordion Footer (360px)" width="48%" style="border-radius: 8px;" />
</p>

### Key Footer & Policy Elements
1. **Verified Government Links**: Direct `target="_blank" rel="noopener noreferrer"` links to official portals:
   - National Portal of India: [india.gov.in](https://www.india.gov.in)
   - Ministry of Agriculture & Farmers Welfare: [agriwelfare.gov.in](https://agriwelfare.gov.in)
   - PM-KISAN Portal: [pmkisan.gov.in](https://pmkisan.gov.in)
   - PMFBY Crop Insurance: [pmfby.gov.in](https://pmfby.gov.in)
   - e-NAM (National Agriculture Market): [enam.gov.in](https://enam.gov.in)
   - Soil Health Card Portal: [soilhealth.dac.gov.in](https://soilhealth.dac.gov.in)
   - India Meteorological Department: [mausam.imd.gov.in](https://mausam.imd.gov.in)
   - Kisan Call Centre / mKisan Portal: [mkisan.gov.in](https://mkisan.gov.in)
2. **Help Strip**: Toll-free Kisan Call Centre (`1800-180-1551`) with one-tap dialing and support email.
3. **Legal Prototype Disclaimer**: Clear notice that KisanVerify is an independent civic hackathon prototype not affiliated with GoI, containing synthetic demo records (no misuse of State Emblems).
4. **Policy Pages Suite**: Complete bilingual (EN/HI) pages for:
   - [About KisanVerify](file:///c:/hackathon/KishanVerify/frontend/src/pages/policies/AboutPage.tsx) (`/about`)
   - [Terms & Conditions](file:///c:/hackathon/KishanVerify/frontend/src/pages/policies/TermsPage.tsx) (`/terms`)
   - [Privacy Policy](file:///c:/hackathon/KishanVerify/frontend/src/pages/policies/PrivacyPage.tsx) (`/privacy`)
   - [Disclaimer](file:///c:/hackathon/KishanVerify/frontend/src/pages/policies/DisclaimerPage.tsx) (`/disclaimer`)
   - [Hyperlinking Policy](file:///c:/hackathon/KishanVerify/frontend/src/pages/policies/HyperlinkPolicyPage.tsx) (`/hyperlinking-policy`)
   - [Copyright Policy](file:///c:/hackathon/KishanVerify/frontend/src/pages/policies/CopyrightPage.tsx) (`/copyright-policy`)
   - [Accessibility Statement](file:///c:/hackathon/KishanVerify/frontend/src/pages/policies/AccessibilityPage.tsx) (`/accessibility`)
   - [Help & FAQ](file:///c:/hackathon/KishanVerify/frontend/src/pages/policies/FaqPage.tsx) (`/faq`)
   - [HTML Sitemap](file:///c:/hackathon/KishanVerify/frontend/src/pages/policies/SitemapPage.tsx) (`/sitemap`)
5. **Accessibility**: `footer[role="contentinfo"]`, `<nav aria-label>`, keyboard focus rings, "Skip to main content", "Back to top", and >5.4:1 WCAG AA contrast ratio.


---

## 🏛️ System Architecture

```
                                      +--------------------------+
                                      |   Farmer Mobile & Web    |
                                      |   Admin Web Dashboard    |
                                      +-------------+------------+
                                                    | (REST / JSON)
                                                    v
+---------------------------------------------------+---------------------------------------------------+
|                                            FastAPI Backend                                            |
|                                                                                                       |
|  +--------------------+   +-----------------------+   +-----------------------+   +----------------+  |
|  | Verification Engine|   | Scheme Recommendation |   |  AI Policy Simplifier |   | PDF Generation |  |
|  | (Deterministic)   |   | (Rule-Based Engine)   |   |  (Gemini + Fallback)  |   | & OCR Intake   |  |
|  +--------------------+   +-----------------------+   +-----------------------+   +----------------+  |
|                                                    |                                                  |
|                                                    v                                                  |
|                               +--------------------+---------------------+                            |
|                               |     SQLAlchemy ORM + SQLite / PG         |                            |
|                               +------------------------------------------+                            |
+-------------------------------------------------------------------------------------------------------+
```

---

## 🎯 Core Engineering Principles

1. **Deterministic Calculations First**: All mathematical reconciliations (differences, deductions, interest rates, eligibility criteria) are calculated strictly in verified, unit-tested Python functions. **The AI never computes or hallucinates financial balances.**
2. **Neutral & Non-Accusatory Tone**: All discrepancy notices explicitly state *"Needs Review"* or *"Possible Discrepancy"*. Explanations guide farmers towards transparent bank verification rather than alleging misconduct or fraud.
3. **Inclusive & Accessible**:
   - Palette: Earthy sage/olive green (`#4A6538`, `#5B7A47`, `#F7F5EC`, `#E4EBD6`) matching rural design standards.
   - Large touch-friendly controls (minimum 48px height) for mobile field use.
   - Native Hindi (`hi-IN`) and English voice input (STT) and voice speech-out (TTS) via Web Speech API.
   - Official downloadable PDF reports with QR verification stamps and audit trails.

---

## 📱 Feature Highlights

### Farmer Portal (Mobile-First & Desktop Adaptive)
- **Home Hub**: Farmer greeting (`Namaste, Ramesh Kumar`), quick speech inquiry mic, 4 core action tiles (My Schemes, My Loan, MSP Payments, Crop Insurance), and attention alerts.
- **Deterministic Verification Engines**:
  - **KCC Loan Verification**: Sanctioned vs. disbursed audit, processing/insurance deductions table, interest subvention audit.
  - **MSP Mandi Verification**: Weight $\times$ MSP benchmark formula vs. bank account credit difference breakdown.
  - **Crop Insurance (PMFBY)**: Assessed loss claim vs. credited compensation tracker.
- **Multilingual AI Assistant**: Conversational explanations powered by Gemini with offline deterministic fallback. Quick question chips, full text-to-speech, and microphone input.
- **Scheme Eligibility Checker**: Dynamic eligibility rule engine covering PM-KISAN, PMFBY, KCC, and State Input Subsidies with document checklists and deadlines.
- **Official Grievance Flow**: Form with 300-character description limit, optional document upload, and automated tracking ticket generation (e.g. `GRV-2025-0891`).
- **Reports & PDF Export**: Instant download of official, tamper-evident discrepancy audit reports generated via ReportLab.

### Bank & Administrative Console
- **Executive Stat Cards**: Real-time counts of Total Processed Records, 100% Verified Accounts, Flagged Discrepancies, and Pending Grievances.
- **Interactive Discrepancy Case Management**: Search and filter by district, branch, or status with one-click case resolution and escalation modal.
- **Data Analytics (Recharts)**: Bar charts for discrepancies by district, status breakdown donuts, and weekly trend analysis.
- **Audit Export**: Single-click CSV export of all audit logs for district lead bank meetings and vigilance reviews.

---

## 🛠️ Tech Stack

- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Lucide Icons, Recharts, canvas-confetti, react-router-dom.
- **Backend**: Python 3.11+, FastAPI, Pydantic v2, SQLAlchemy ORM, SQLite (`kisanverify.db`), ReportLab, PyMuPDF.
- **AI Intelligence**: Google Gemini API via `google-genai` SDK with deterministic rule-based template fallback.
- **Voice Interactivity**: Browser Web Speech API (`SpeechRecognition` & `speechSynthesis`) in Hindi and English.
- **Testing**: Pytest with automated coverage for zero-difference, negative difference, deduction breakdowns, and non-accusatory language rules.

---

## 🚀 Quickstart & One-Command Startup

### Prerequisites
- **Node.js**: v18+ (v20+ recommended)
- **Python**: v3.11+
- **Git**

---

### Option A: One-Command Start (Recommended for Development)

Clone the repository and run setup once:
```bash
git clone https://github.com/yaminii-sahu/KishanVerify.git
cd KishanVerify

# 1. Automated cross-platform setup (virtualenv, python deps, node deps)
npm run setup

# 2. Launch backend, frontend with proxy, and open browser automatically
npm start
```

> **Windows One-Click**: You can also simply double-click `start.bat` in the root folder.  
> **macOS / Linux**: Run `./start.sh`.  
> **VS Code**: Simply open this folder in VS Code — `.vscode/tasks.json` starts servers automatically.

The browser will open at [http://localhost:5173](http://localhost:5173) with automatic proxying to the FastAPI backend at [http://localhost:8000](http://localhost:8000). A connection gate smoothly transitions into the app as soon as the backend `/health` endpoint responds.

---

### Option B: Single-Port Production Mode (No Vite, Single Port 8000)

If you want to run the entire application (React SPA + FastAPI backend + PDF generator) from a single port:

```bash
npm run build:serve
```
This builds the frontend production bundle and mounts it directly inside FastAPI with SPA deep-link fallback. Open [http://localhost:8000](http://localhost:8000).

---

### Option C: Docker Containerization

To run KisanVerify inside an isolated container with Tesseract OCR pre-installed:

```bash
docker compose up --build
```
Access the application at [http://localhost:8000](http://localhost:8000).

---

### Option D: Manual Component Startup

<details>
<summary>Click to view manual backend and frontend steps</summary>

#### Backend
```bash
cd backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
python -m uvicorn app.main:app --reload --port 8000
```
Interactive API docs: [http://localhost:8000/docs](http://localhost:8000/docs)  
Health status: [http://localhost:8000/health](http://localhost:8000/health)

#### Frontend
```bash
cd frontend
npm install
npm run dev
```
Frontend development server: [http://localhost:5173](http://localhost:5173)
</details>

---

## 🛠️ Troubleshooting & FAQs

### 1. Port 8000 or 5173 Already in Use
- **Port 8000 (Backend)**: If another process occupies port 8000, find and stop it:
  - Windows: `netstat -ano | findstr :8000` then `taskkill /PID <PID> /F`
  - macOS/Linux: `lsof -i :8000 -t | xargs kill -9`
- **Port 5173 (Frontend)**: Vite will automatically suggest port 5174 if 5173 is busy. The Vite dev proxy forwards requests seamlessly to `http://127.0.0.1:8000`.

### 2. Python Environment & Requirements
- `npm run setup` automatically creates `.venv` inside `backend/` and installs all packages from `backend/requirements.txt`.
- If your system defaults to `python3` instead of `python`, the setup script automatically falls back to `python3`.
- You can manually test backend health at any time by running:
  ```bash
  npm test
  ```

### 3. Tesseract OCR Note
- **Digital / Computer-Generated PDFs**: PyMuPDF (`fitz`) handles sanction letters and text-based PDFs natively without external dependencies.
- **Scanned Photos / Images**: Tesseract is used for scanned documents. If `tesseract` is not installed on the host system PATH, the loan verification form gracefully falls back to structured manual entry with full validation, or you can run via Docker where Tesseract is pre-configured.

### 4. Database Reset or Re-seeding
- On startup, KisanVerify automatically initializes the database schema and seeds synthetic demo data if tables are empty.
- To reset demo data to pristine condition, delete `kisanverify.db` in the root or `backend/` directory and restart the app.

---

## 🧪 Running Automated Tests

Run the complete backend verification suite:
```bash
npm test
# or
backend/.venv/Scripts/python -m pytest backend/tests -v
```

All 29 test cases validate:
- Loan verification arithmetic ($80,000 - 70,000 = 10,000$ discrepancy).
- Zero-difference exact match confirmation.
- Negative difference (excess credit) handling.
- Mandatory non-accusatory phrasing verification (ensuring terms like "fraud" or "scam" never appear).
- Scheme eligibility rule engine logic across small/marginal farmers.
- AI bilingual translation and fallback consistency.

---

## 🎙️ AI Voice Call Support & Rural Telephony Engine

KisanVerify features an intelligent, multi-turn AI Voice Call Support system specifically designed for Indian farmers with varying literacy levels. It can be accessed directly in the web/mobile app or via standard telephony/IVR phone calls.

### Architecture Overview
```
+----------------------------------------------------------------------------------------------------+
|                                KISANVERIFY VOICE CALL SUPPORT STACK                                |
+------------------------------------+----------------------------------+----------------------------+
|  Frontend Voice Interface          |  Deterministic Tool Layer        |  Speech & Safety Guardrail |
+------------------------------------+----------------------------------+----------------------------+
| - VoiceCallModal with live audio   | - `get_records_summary`          | - Mandatory AI disclosure  |
| - Sage/Olive animated states:      | - `get_loan_status` (KCC)        | - Phonetic currency TTS    |
|   (Listening, Thinking, Speaking)  | - `get_msp_status` (Mandi)       |   (₹10,000 -> "दस हज़ार")  |
| - Synchronized live action cards   | - `get_claim_status` (PMFBY)     | - Caller PIN auth (1234)   |
| - Suggested quick-tap phrases      | - `get_eligible_schemes`         | - Privacy masked numbers   |
| - Local human office directory     | - `get_mandi_prices` / `weather` | - Verbal confirmation flow |
| - Web Speech API (hi-IN & en-IN)   | - `raise_grievance` / `callback` | - Turn rate limits (20 max)|
+------------------------------------+----------------------------------+----------------------------+
```

### Key Technical Pillars:
1. **Zero Hallucination Guarantee**: All numbers, deductions, rates, dates, and official URLs are queried deterministically in Python from the farmer's verified database records. The LLM only rephrases verified facts; it never invents or computes numbers.
2. **Verbal Confirmation Before Write Actions**: When a farmer verbally requests to file a grievance or schedule an officer callback, the assistant asks for explicit spoken confirmation (*"Do you want me to record this officially? Say yes or no."*) before executing the write.
3. **Phonetic Spoken Currency**: Standard TTS models mispronounce `₹10,000` or read raw symbols. The voice orchestrator automatically maps rupee amounts to *"दस हज़ार रुपये"* in Hindi and *"ten thousand rupees"* in English.
4. **Provider-Agnostic Telephony Adapter**: Feature-flagged (`VOICE_TELEPHONY_ENABLED=false` by default). Includes `MockTelephonyAdapter` producing valid TwiML XML (`<Say>`, `<Gather>`, `<Hangup>`) and a missed-call-to-callback automation pipeline.
5. **Privacy by Design**: Masked account numbers (`SBIN*******1234`), right-to-be-forgotten endpoint (`DELETE /api/v1/voice/history/{farmer_id}`), and in-memory rate limiting (max 20 turns per session, max 5 calls per hour).

---

## 🌐 Multilingual Architecture (11 Regional Indian Languages)

KisanVerify features a comprehensive internationalization (i18n) framework powered by `react-i18next`, with namespace-based string catalogs, per-script typography, and an automated verification suite.

### Supported Languages & Review Status

| Language | Code | Script | Review Status | Reviewed By / Source | TTS Audio Availability |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **English** | `en` | Latin | **Reviewed** | KisanVerify Team | Available (`en-IN`) |
| **हिन्दी (Hindi)** | `hi` | Devanagari | **Reviewed** | Agricultural Domain Reviewer | Available (`hi-IN`) |
| **मराठी (Marathi)** | `mr` | Devanagari | *Machine Draft* | Automated Translation | Available (`mr-IN`) |
| **ગુજરાતી (Gujarati)** | `gu` | Gujarati | *Machine Draft* | Automated Translation | Available (`gu-IN`) |
| **ਪੰਜਾਬੀ (Punjabi)** | `pa` | Gurmukhi | *Machine Draft* | Automated Translation | Available (`pa-IN`) |
| **বাংলা (Bengali)** | `bn` | Bengali | *Machine Draft* | Automated Translation | Available (`bn-IN`) |
| **ଓଡ଼ିଆ (Odia)** | `or` | Odia | *Machine Draft* | Automated Translation | *Transcript Only* (Notice shown) |
| **தமிழ் (Tamil)** | `ta` | Tamil | *Machine Draft* | Automated Translation | Available (`ta-IN`) |
| **తెలుగు (Telugu)** | `te` | Telugu | *Machine Draft* | Automated Translation | Available (`te-IN`) |
| **ಕನ್ನಡ (Kannada)** | `kn` | Kannada | *Machine Draft* | Automated Translation | Available (`kn-IN`) |
| **മലയാളം (Malayalam)** | `ml` | Malayalam | *Machine Draft* | Automated Translation | Available (`ml-IN`) |

> [!NOTE]
> **Draft Language Disclaimer**: For all regional languages marked *Machine Draft*, a prominent disclaimer banner (`DraftLanguageBanner`) appears at the top of the screen: *"Translation in review: Please verify critical scheme figures with your bank branch or the official portal."* This banner is absent for reviewed languages (`en`, `hi`).

> [!IMPORTANT]
> **Deterministic Calculation Guarantee**: All numbers, subsidy amounts, interest rates, and loan reconciliation figures are computed deterministically in Python. The AI never alters, rounds, or calculates numbers. Financial numbers use Indian comma grouping (e.g., `₹1,25,000`).

---

### How to Add a New Language (5-Step Checklist)

Adding any new Indian regional language requires only adding one folder and registering its metadata:

1. **Step 1: Copy the English Baseline Directory**
   ```bash
   cp -r frontend/src/locales/en frontend/src/locales/{lang_code}
   ```
2. **Step 2: Translate Namespaces Using the Approved Glossary**
   Translate strings in the 16 namespace files (`common.json`, `nav.json`, `loans.json`, `msp.json`, `insurance.json`, etc.) following [frontend/src/locales/glossary.md](frontend/src/locales/glossary.md). Maintain neutral, non-accusatory terminology (use *"difference"* or *"may need review"*, never accusatory words like *"fraud"*).
3. **Step 3: Set `_meta` Review Status in All JSON Files**
   In each translated JSON file, set the review status metadata:
   ```json
   "_meta": {
     "language": "mr",
     "namespace": "loans",
     "review_status": "machine_draft",
     "reviewed_by": null,
     "last_updated": "2026-11-29"
   }
   ```
4. **Step 4: Register in `frontend/src/lib/languages.ts`**
   Add the language entry to `LANGUAGE_REGISTRY` with its code, native script name, font family, and TTS availability flag (`ttsSupported: true` or `false`).
5. **Step 5: Verify Integrity with Automated CI Tooling**
   ```bash
   npm --prefix frontend run i18n:check
   ```
   The checker verifies 100% key parity across all 16 namespaces and flags any missing keys, extra keys, or mismatched `{{placeholder}}` variables.

---

### Typography, Font Licensing & PDF Multi-Script Rendering

- **Web Typography**: Google Fonts (`Noto Sans` family) loaded for all 9 Indic scripts:
  - Noto Sans Devanagari, Gujarati, Gurmukhi, Bengali, Oriya, Tamil, Telugu, Kannada, Malayalam.
  - Licensed under the open-source **SIL Open Font License (OFL)**.
  - Script-specific CSS `:lang()` selectors with increased `line-height` (1.5 - 1.65) to eliminate matra clipping.
- **PDF Report Rendering**: Multi-script PDF exports utilize `Nirmala.ttc` (subfontIndex=0) registered in ReportLab, correctly rendering all 9 Indic scripts and complex ligatures without box artifacts (`.notdef`).

---

## 🌾 Farmer Profile, Loan Lifecycle, Bank Grievance Routing & Deep-Linking

KisanVerify includes comprehensive modules for multi-asset farmer profiling, loan application status transparency, institutional bank grievance workflows, and deterministic report deep-linking:

```
+----------------------------------------------------------------------------------------------------+
|                         EXTENDED FINANCIAL TRANSPARENCY MODULES                                    |
+-----------------------------------+-----------------------------------+----------------------------+
|  Multi-Asset Farmer Profile       |  Loan Application Lifecycle       |  Bank-Routed Grievances    |
+-----------------------------------+-----------------------------------+----------------------------+
| - Multi-land parcels (owned/rent) | - 4-stage lifecycle stepper:      | - Automatic bank routing   |
| - Multi-crop entries per season   |   Applied -> Review ->            |   (SBI, CRGB, Coop Bank)   |
| - Multi-bank accounts (1 primary) |   Sanctioned -> Disbursed         | - Bank officer live action |
| - Verhoeff Aadhaar verification   | - "Not sanctioned yet" state      |   (Ack, Request, Resolve)  |
| - Masked PAN (ABCDE****F)         | - Progressive document meter      | - Farmer reply workflow    |
| - Zero storage of full identities | - Deterministic statutory reasons | - Audit trail timeline     |
+-----------------------------------+-----------------------------------+----------------------------+
```

### 1. Editable Farmer Profile (`/farmer/profile`)
- **Multiple Land Parcels (`LandParcel`)**: Farmers can manage multiple land holdings across villages and survey/khasra numbers, specifying ownership type (`owned`, `tenant-rented`, `sharecropper`, `other`), area in acres or hectares, irrigation infrastructure, and lease start/end dates.
- **Multiple Crops per Parcel/Season (`CropEntry`)**: Each parcel tracks season-specific crops (e.g. Swarna Paddy in Kharif, Sharbati Wheat in Rabi) with sown area, sowing dates, and harvest milestones.
- **Multiple Bank Accounts (`BankAccount`)**: Complete bank account management with branch names, IFSC validation, and enforced single-primary designation for DBT and MSP disbursements.
- **Identity Privacy by Design**:
  - **Aadhaar**: Never stored or displayed in full. Only the last 4 digits are retained, validated on both client and server using the official **Verhoeff checksum algorithm**.
  - **PAN**: Masked format (`ABCDE****F`) stored and displayed.
  - **Bank Accounts**: Displayed with last 4 digits only (`XXXXXX1234`).
  - Transparent *"Why we ask & how your data is protected"* legal banner displayed directly on the profile form.

### 2. Loan "Not Sanctioned" Lifecycle & Reasons (`/farmer/loans`)
- **4-Stage Application Stepper**: Visual tracking through `Applied` → `Under Review` → `Sanctioned` (or *"Not Sanctioned Yet (May need review)"*) → `Disbursed`.
- **Progressive Document Meter**: Itemized checklist (e.g., *"2 of 4 provided (50%)"*) distinguishing uploaded, missing, and expired documents with a direct *"Upload Now"* action to the farmer's document vault.
- **Deterministic Statutory Reasons**: Clear non-accusatory reason codes (`MISSING_MANDATORY_DOCS`, `RENTED_LAND_LEASE_EXPIRED`, `PROFILE_INCOMPLETE`, `ELIGIBILITY_UNMET`).
- **Official Legal Citations**: Directly cites the **RBI Master Direction on Kisan Credit Card (KCC)** (*FIDD.CO.FSD.BC.No.6/05.05.010/2018-19*) guaranteeing zero processing fee up to ₹3 Lakh and mandatory written justification for pending applications within 14 days.

### 3. Grievance Routing to Bank/Admin Queue (`/admin/complaints` & `/farmer/grievances`)
- **Automatic Bank Routing**: Grievances filed by farmers are automatically assigned to the relevant lending bank branch or MSP procurement agency.
- **Live Bank Officer Console**: Institutional dashboard with bank filter tabs (All, State Bank of India, Chhattisgarh Rajya Gramin Bank, District Central Coop Bank), status filters, and real-time grievance counts.
- **Full Action Modal**: Officers can Acknowledge, Request Additional Documents, Provide Official Responses, Resolve, or Escalate cases with timestamped notes.
- **Farmer Interactive Reply**: When a bank requests clarification (`Awaiting Farmer Info`), the farmer sees an actionable prompt in their portal to submit documents or reply directly.
- **Chronological Audit Trail**: Complete event history (`GrievanceEvent`) with timestamps and officer badges.

### 4. "View Report" Deep-Linking
- Clicking *"View Report"* from any loan card, MSP procurement audit, or crop insurance claim immediately opens that specific report detail page (`/farmer/reports/:reportId` or `/admin/reports/:reportId`) rather than redirecting to a generic list.
- Backed by an idempotent backend endpoint `POST /api/v1/reports/get-or-create` and enhanced `GET /api/v1/reports/detail/{report_ref}` supporting both report IDs and record references (`LN-2024-8812`, `REC-PTN-2024-441`, `CLM-PMFBY-2024-7711`).

---

## 🔐 Authentication, RBAC & Cross-Domain Session Architecture

KisanVerify implements production-grade, role-based authentication across the FastAPI backend and React SPA:

### 1. Cross-Domain Session & Token Flow (Vercel Frontend + Render Backend)
- **Access Token**: Short-lived **15-minute JWT** (`HS256`) stored strictly **in React memory** (`tokenStore.ts`) — never persisted to `localStorage`.
- **Refresh Token**: Rotating **7-day** (or **30-day** with *"Remember me"*) opaque token stored **SHA-256 hashed** in `refresh_sessions` and delivered via an **`httpOnly`, `Secure`, `SameSite=None`** cookie (in production; `SameSite=Lax` locally) with explicit `CORS_ORIGINS` allowlist and `allow_credentials=True`.
- **Silent Refresh & Reuse Detection**: On page reload, `AuthContext` restores the session via `POST /api/v1/auth/refresh` before `<RequireAuth>` evaluates redirects. Presenting a revoked refresh token immediately revokes all active sessions for that user.
- **Security Hardening**: Passwords are hashed with **Argon2id** (`argon2-cffi`), validated against a minimum 8-character policy + common password blocklist, and protected by per-IP/per-account rate limiting and temporary account lockout (5 failures -> 15 min lock).

### 2. Roles, Access Control & Bank Officer Invites
- **`farmer`** (self sign-up via `/signup` with 6-digit OTP): Can access only their own profile, loans, MSP records, claims, documents, grievances, and reports.
- **`bank_officer`** (invite-only via `/accept-invite`): Bound to a single `bank_id` (e.g., *State Bank of India*). Can view and act only on cases and grievances assigned to their bank.
- **`admin`** (invite-only / seeded): Full oversight across all banks, analytics, and officer invite management (`/admin/settings`).
- **Creating a Bank Officer**: Log in as `admin`, open **Admin Console → Settings → Bank Officer & Admin Invitations**, enter the officer's email and assigned bank, and share the generated single-use, 48-hour invite link.

### 3. OTP Verification & Providers
- 6-digit codes generated with Python's CSPRNG (`secrets.randbelow`), stored SHA-256 hashed, expiring in 10 minutes (max 5 attempts).
- Pluggable `OTPProvider`: `ConsoleOTPProvider` (local dev server logs), `SMTPEmailOTPProvider` (`SMTP_*` env vars), and `SMSProviderStub` (Twilio/MSG91 env vars). In production without SMS configured, falls back to email OTP; if neither is configured, returns a clear `503` message instead of silently skipping verification.

### 4. Demo Mode (Synthetic Demo Data Only)
Demo accounts are **for evaluation/demo purposes only** (`is_demo=True`, exempt from OTP) and are accessible via the **"Try Demo Mode"** button on `/login`:
- **Demo Farmer**: `+919876543210` / `DEMO_FARMER_PASSWORD` (default `DemoFarmer@2026`)
- **Demo Bank Officer (SBI)**: `officer.durg@sbi.co.in` / `DEMO_OFFICER_PASSWORD` (default `DemoOfficer@2026`)
- **Demo Admin**: `admin@kisanverify.local` / `DEMO_ADMIN_PASSWORD` (default `DemoAdmin@2026`)

---

## 🌐 Production Deployment Architecture

KisanVerify is deployed across high-availability cloud platforms:

| Component | Platform | URL / Configuration | Notes |
| :--- | :--- | :--- | :--- |
| **Backend API** | **Render** | `https://kishanverify.onrender.com` | FastAPI backend with SQLite/PostgreSQL, ReportLab PDF, and Gemini AI. |
| **Frontend SPA** | **Vercel** / **Render** | `https://kishanverify.vercel.app` (or custom domain) | React 18 + Vite production build with SPA rewrite fallback to `/index.html`. |

### Resolving Vercel `404 DEPLOYMENT_NOT_FOUND`
If visiting `https://kishanverify.vercel.app` displays `404 DEPLOYMENT_NOT_FOUND`:
1. **Repository Linkage**: In your Vercel Dashboard, ensure the GitHub repository `yaminii-sahu/KishanVerify` is imported and assigned to the project name `kishanverify`. (If the project was created under `kishan-verify`, add the domain alias `kishanverify.vercel.app` under **Project Settings → Domains**).
2. **Root Directory Setting**: In Vercel Project Settings, set **Root Directory** to `frontend` (or keep root with Build Command: `npm run build` and Output Directory: `frontend/dist`).
3. **Environment Variable**: Set `VITE_API_URL=https://kishanverify.onrender.com` in Vercel Project Settings so the frontend communicates with the active production backend.
4. **Trigger Deployment**: In Vercel, click **Deployments → Redeploy** (or push any commit to `main`) to generate the initial production build.

---

## 🎬 End-to-End Demo Walkthrough

1. **Login & Role Selection**:
   - Access [http://localhost:5173](http://localhost:5173).
   - Click **"Demo: Farmer Login"** to enter as Ramesh Kumar (Durg, Chhattisgarh).
2. **Review Home Dashboard**:
   - Notice the prominent banner: *"2 Records Need Attention"*.
   - Tap on the **"My Loan"** tile.
3. **Verify Loan Discrepancy**:
   - The form automatically loads Ramesh's Kisan Credit Card record: Sanctioned ₹80,000 vs. Disbursed ₹70,000.
   - Click **"Verify Details"**.
   - Review the calculated ₹10,000 difference and itemized deductions (processing fee ₹500, crop insurance premium ₹1,200, unreleased balance ₹8,300).
4. **Bilingual AI Voice Explanation**:
   - Click **"Explain in Hindi (हिंदी में समझें)"** to receive a clear, empathetic explanation:
     > *"नमस्ते रमेश जी, आपके किसान क्रेडिट कार्ड ऋण में ₹10,000 का अंतर दिख रहा है..."*
   - Click the audio button to hear the explanation read aloud.
5. **Download Official Audit Report**:
   - Click **"Download Discrepancy Report"** to view and download the official stamped PDF.
6. **Switch to Bank/Admin Console**:
   - Click the header role switcher or navigate to `/admin`.
   - Observe the real-time stat cards and the flagged case for Ramesh Kumar.
   - Click **"Review"** to inspect the case details and mark it as **"Resolved"** with an official note.

---

## ⚖️ Legal & Ethical Transparency

- **Synthetic Data**: All names, account numbers, and land parcels shown are strictly synthetic demo data for evaluation purposes.
- **Advisory Only**: KisanVerify is an independent verification tool. Findings should be confirmed with the respective bank branch or agricultural department.

---

*Developed for the Agricultural Financial Transparency Hackathon.*  
*Repository: [https://github.com/yaminii-sahu/KishanVerify.git](https://github.com/yaminii-sahu/KishanVerify.git)*

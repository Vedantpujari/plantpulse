# PlantPulse — Research-First Manufacturing Operations Intelligence

> **One open-source, self-hostable platform that helps small & medium factories move from fragmented spreadsheets and reactive breakdowns to explainable, closed-loop operations.**

| Status | Live Demo | Health Check | License |
| --- | --- | --- | --- |
| Live Production MVP (Verified) | [plantpulse-zeta.vercel.app](https://plantpulse-zeta.vercel.app) | [`/api/health`](https://plantpulse-zeta.vercel.app/api/health) | [MIT](LICENSE) |

> **Honesty & Transparency Notice**
> - **Not an invention claim:** OEE monitoring, CMMS, MES, energy analytics, MQTT/OPC UA, and anomaly detection already exist in enterprise products (Siemens Opcenter, IBM Maximo, PTC ThingWorx, Microsoft Fabric/Azure IoT Ops) and open-source tools (ERPNext, ThingsBoard, Node-RED, Grafana, Atlas CMMS). PlantPulse focuses strictly on **affordable, single-stack integration for brownfield MSMEs**.
> - **Simulated telemetry:** All pre-seeded readings represent a fictional Pune auto-component unit (*Sahyadri Precision Components*) and carry `is_simulated = true` in the database, APIs, CSV exports, SQL views, and UI badges.
> - **No fake ML accuracy:** Anomaly alerts use **transparent deterministic rules + rolling statistical z-scores**, not an unvalidated black-box failure-prediction model.

---

## 1. Which Real Problem Does It Solve?

Indian manufacturing MSMEs—especially Tier-2/Tier-3 automotive suppliers and energy-intensive clusters—face four well-documented operational hurdles:

| Problem | Verified Evidence |
| --- | --- |
| **Legacy brownfield machinery** | SIDBI (*Indian MSMEs at the Next Frontier*, 2025–2026) reports **28.8%** manual and **47.3%** semi-automated processes; NITI Aayog (*Designing a Policy for Medium Enterprises*, May 2025) reports **82%** of medium enterprises lack integrated AI/IoT tools. |
| **Cost & credit barrier** | SIDBI estimates an addressable MSME credit gap of **₹29.2 lakh crore**. Enterprise MES/EAM suites cost tens to hundreds of thousands of USD/year, while stitching 3–4 OSS tools requires scarce IT/OT engineers. |
| **Hidden energy leakage** | BEE / GEF-UNIDO-BEE notes energy accounts for **20%–30%** of production costs in energy-intensive MSME clusters; July 2025 launched the **₹1,000 crore ADEETIE** scheme requiring M&V audits. |
| **Low trust in opaque alerts** | Pietsch et al. (2024, *JMMP*, DOI `10.3390/jmmp8060277`) shows black-box AI alerts face shop-floor resistance and recommends interpretable, hybrid diagnostics. |

Full citations, competitor comparison, and `CONDITIONAL BUILD` decision: [`docs/RESEARCH_AND_DECISION.md`](docs/RESEARCH_AND_DECISION.md).

---

## 2. How PlantPulse Changes the Factory Procedure (Before vs. After)

| Area | Traditional MSME Procedure (Before) | With PlantPulse (After) |
| --- | --- | --- |
| **Shift Data Capture** | Paper logbooks, whiteboards, isolated Excel files | Validated CSV upload with row-level error preview + optional live/API ingestion in one schema |
| **OEE & Target Tracking** | Manually averaged at end of week/month | Instant weighted `OEE = A × P × Q` across lines, shifts, and machines (no Simpson's-paradox averaging) |
| **Quality & Energy Correlation** | Quality rejects & electricity bills checked separately | Defect Pareto, `kWh / good unit`, and idle power waste linked directly to machine run state |
| **Issue Discovery** | Reactive firefighting after major breakdown or customer complaint | Auditable rule + rolling z-score alerts with exact formula, baseline, z-score, and correlated evidence |
| **Maintenance Closure** | Informal verbal requests; no proof a repair worked | Closed-loop **Alert → Work Order → Mandatory Root Cause → Post-Fix OEE Verification** |
| **Software Cost** | High USD SaaS/enterprise licensing or multi-tool integration | ₹0 license cost, Docker/PostgreSQL self-hostable |

---

## 3. How It Works (End-to-End Flow)

1. **Ingest:** Import shift logs via validated CSV (preview checks machine codes, shifts, time ranges, and count sums *before* writing) or generate clearly labeled `SIMULATED` demo data.
2. **Compute:** Server-side Pandas/NumPy engine computes weighted `OEE`, `FPY`, `MTTR`, `MTBF`, `kWh / good unit`, idle energy share, and Pareto rankings strictly from PostgreSQL/SQLite records.
3. **Explain:** Diagnostic engine scans recent shifts against per-machine thresholds and prior-shift baselines (minimum sample guard), surfacing exact math + data-quality notes + suggested checks.
4. **Act & Verify:** Maintenance engineers convert any alert into a tracked Work Order (`open → assigned → in_progress → resolved → verified`). Resolving requires a root-cause code and summary and automatically closes the linked alert.
5. **Report:** Export clean CSVs or connect **Power BI Desktop** directly to `db/postgres_views.sql` using the provided DAX measures ([`docs/API_AND_BI_GUIDE.md`](docs/API_AND_BI_GUIDE.md)).

See Mermaid system architecture & database ER diagrams: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## 4. Tech Stack & Security

- **Frontend:** React 18, TypeScript (strict), Vite (code-split vendor chunks), Tailwind CSS v4, Recharts, Lucide Icons
- **Backend:** Python, FastAPI, Pydantic v2, SQLAlchemy 2.0, Pandas, NumPy
- **Auth & RBAC:** Argon2id password hashing (`argon2-cffi`), RFC 7519 HS256 JWT (`hmac.compare_digest`), server-side role enforcement (`owner`, `production_manager`, `maintenance_engineer`, `quality_inspector`)
- **Database & BI:** PostgreSQL 16 (`docker-compose.yml` / `render.yaml`) with zero-config SQLite fallback for local development; Power BI-ready SQL views
- **Quality & CI:** `14/14` passing `pytest` tests ([`docs/TEST_REPORT.md`](docs/TEST_REPORT.md)), GitHub Actions workflow (`.github/workflows/ci.yml`)

---

## 5. Free Public Hosting Guide (5 Minutes)

### Step A — Push to GitHub
```powershell
git add .
git commit -m "PlantPulse: research-first manufacturing BI & closed-loop maintenance MVP"
git remote add origin https://github.com/<your-username>/plantpulse.git
git push -u origin main
```

### Step B — Deploy Backend + PostgreSQL 16 on Render (`render.yaml`)
1. Go to [render.com](https://render.com) → **New → Blueprint** → select your `plantpulse` GitHub repo.
2. Render automatically provisions `plantpulse-db` (PostgreSQL) + `plantpulse-api` (FastAPI) with auto-generated `JWT_SECRET` and `DISABLE_DEMO_RESET=true` (so public visitors cannot wipe demo data).
3. Copy your backend URL (e.g., `https://plantpulse-api.onrender.com`).

### Step C — Deploy Frontend on Vercel (`frontend/vercel.json`)
1. Go to [vercel.com](https://vercel.com) → **Add New Project** → import your repo with **Root Directory = `frontend`**.
2. Add Environment Variable: `VITE_API_BASE_URL = https://plantpulse-api.onrender.com`.
3. Deploy, then copy your Vercel URL back into Render's `CORS_ORIGINS` env var and redeploy backend.

*(Demo credentials on login screen: `owner@plantpulse.local` / `owner123`, `prod@plantpulse.local` / `prod123`, `maint@plantpulse.local` / `maint123`, `quality@plantpulse.local` / `qual123`.)*

---

## 6. Local Quick Start

```powershell
# Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# Frontend (new terminal)
cd frontend
npm install
npm run dev
```
Open `http://127.0.0.1:5173` (API docs: `http://127.0.0.1:8000/docs`).

---

## 7. Known Limitations & Futuristic Roadmap

**Current limitations:**
- Not yet field-piloted on a real factory floor (validated with simulated scenarios and CSV fixtures).
- No native PLC/Modbus/OPC UA drivers in MVP.
- Browser screenshots should be added under `docs/screenshots/` once captured from your hosted URL.

**Futuristic enhancements (evidence-driven, not hype):**
1. **Low-cost Edge Adapter (MQTT / Node-RED):** Bridge retrofitted CT clamps, vibration nodes, or legacy PLCs into PlantPulse's existing schema.
2. **Validated Predictive Maintenance (ML):** Introduce Scikit-learn survival/failure models *only* after collecting real labeled run-to-failure factory data and passing out-of-time backtesting.
3. **ADEETIE / Energy Audit Exports:** Automated Investment-Grade Energy Audit (IGEA) & M&V summary packs for Indian MSME compliance.
4. **Multi-Plant Benchmarking & Shift Copilot:** Cross-unit anonymized comparisons and natural-language SQL/diagnostic querying grounded in verified records.
5. **Automated PM Calendar & Spare-Parts Thresholds:** Preventive schedules linked to real machine runtime hours.

---

## 8. Build Methodology & Contribution Disclosure

This project was developed as a Computer Engineering portfolio piece using a **research-first methodology** and AI-assisted coding for rapid scaffolding and iteration. The author owns problem validation, scope decisions (including rejecting unvalidated ML claims and overengineering), architecture review, end-to-end testing, and deployment configuration.

## Documentation Index
- [`docs/RESEARCH_AND_DECISION.md`](docs/RESEARCH_AND_DECISION.md) — Phase 1–6 research, competitor matrix & decision report
- [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) — Architecture & ER Mermaid diagrams
- [`docs/API_AND_BI_GUIDE.md`](docs/API_AND_BI_GUIDE.md) — API endpoints & Power BI/DAX measures
- [`docs/TEST_REPORT.md`](docs/TEST_REPORT.md) — Automated verification results

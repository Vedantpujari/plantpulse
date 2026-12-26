# PlantPulse — Research, Validation & Project Decision Report (Phases 1–6)

> **Status:** Research Complete — **Awaiting Approval Before Implementation (Phase 7)**  
> **Decision:** **CONDITIONAL BUILD** (Scoped, evidence-backed Unified Shop-Floor Operations & Closed-Loop Maintenance MVP — *not* an enterprise MES clone and *not* a speculative black-box AI predictive maintenance claim.)  
> **Honesty Policy:** No invented statistics, no unvalidated ML accuracy claims, no simulated telemetry disguised as real factory data, and no existing market capabilities presented as inventions.

---

## Executive Summary

Indian manufacturing MSMEs—especially Tier-2/Tier-3 automotive component suppliers and energy-intensive industrial clusters—face well-documented operational hurdles: **manual/semi-automated brownfield machinery**, **fragmented shop-floor data** (registers, spreadsheets, disconnected systems), **thin margins & capital constraints** (making enterprise MES/EAM suites inaccessible), **high energy cost exposure**, and **reactive maintenance without traceable root-cause loops**.

At the same time, **OEE dashboards, predictive maintenance, machine monitoring, MES, CMMS, MQTT/OPC UA, and AI anomaly detection already exist** in mature commercial and open-source products. **PlantPulse invents none of these categories.**

The defensible product wedge for a student-built, portfolio-grade platform is **narrow and practical**: unifying **mixed-source ingestion** (manual CSV/Excel shift logs + simulated/MQTT machine telemetry), **OEE + Quality + Energy-per-good-unit + Maintenance Work Orders** inside **one transparent PostgreSQL data model**, paired with **explainable rule/statistical diagnostics** (exact formulas, thresholds, correlated causes) and a **closed-loop Anomaly → Work Order → Resolution → Verification workflow**, self-hostable at zero software-licensing cost.

---

## Phase 1 — Verified Manufacturing Problems (Indian MSMEs & Automotive Suppliers)

Every figure below comes directly from named government, development-bank, industry-body, or peer-reviewed sources. Where no reliable national percentage exists in the retrieved primary sources, we state that explicitly rather than inventing one.

### Problem 1: Low Industry 4.0 Integration & Legacy Brownfield Equipment
1. **What exactly is the problem?** Most smaller Indian factories run older, non-networked mechanical or semi-automated machinery without native OPC UA/MQTT interfaces. Replacing lines is financially unviable; retrofitting requires IT/OT integration expertise that MSMEs rarely have in-house.
2. **Who experiences it?** Factory owners, plant engineers, and production managers in micro, small, and medium discrete/machining units (automotive Tier-2/Tier-3, engineering goods, toolrooms).
3. **Frequency & severity:** Structural and daily. Limits live visibility into run-state, cycle times, and machine health.
4. **Evidence:**
   - **NITI Aayog** (*Designing a Policy for Medium Enterprises*, May 2025; summarized via [PIB](https://www.pib.gov.in)): **82% of medium enterprises** do not integrate advanced Industry 4.0 technologies (AI/IoT) into core operations.
   - **SIDBI** (*Indian MSMEs at the Next Frontier: Scaling Capabilities, Competitiveness and Growth*, 2025–2026 Annual MSME Report; [SIDBI](https://www.sidbi.in)): Surveyed manufacturing MSMEs show **47.3%** semi-automated, **22.5%** CNC/fully automated, and **28.8%** primarily manual operations. Overall Technology Adoption capability scores **6.8/10** (micro: **6.3**, small: **6.9**, medium: **7.1**).
   - **Ministry of Heavy Industries / SAMARTH Udyog Bharat 4.0** ([SAMARTH Udyog](https://www.samarthudyog-i40.in), [C4i4 Lab Pune](https://www.c4i4.org), [CMTI](https://www.cmti.res.in), [IISc I4.0India](https://www.iisc.ac.in)): Government explicitly funds CEFC demo centres (CMTI SMDDC retrofitting conventional machines/5-axis VMCs; IISc running contrasting *labour-intensive legacy* vs *automation-intensive* lines) specifically because legacy MSME equipment lacks affordable smart connectivity.
   - **Peer-reviewed:** Kamble, Gunasekaran & Sharma (2018), *Computers in Industry*, DOI: [10.1016/j.compind.2018.06.004](https://doi.org/10.1016/j.compind.2018.06.004); Mittal et al. (2018), *Journal of Manufacturing Systems*, DOI: [10.1016/j.jmsy.2018.10.005](https://doi.org/10.1016/j.jmsy.2018.10.005).
5. **Business consequences:** Poor capacity utilization, delayed issue discovery, inability to meet digital traceability mandates from OEM/Tier-1 buyers, and lost export competitiveness.
6. **Affected industries:** Automotive components, machine tools, metal fabrication, plastics/moulding, textiles, general engineering.

### Problem 2: Data Fragmentation Across Production, Maintenance & Quality
1. **What exactly is the problem?** Production logs (shift output, stoppages), maintenance logs (breakdowns, repairs), and quality checks (scrap, rework, batch defects) are kept in isolated paper logbooks, spreadsheets, or standalone software islands—preventing cross-team correlation.
2. **Who experiences it?** Production managers (can't see root cause of missed targets), maintenance engineers (lack operating context before failure), quality inspectors (hard to trace defect spikes back to machine drift or operator/shift changes), and owners (no unified shift review).
3. **Frequency & severity:** Every shift handoff and every breakdown/rejection investigation.
4. **Evidence:**
   - **SIDBI** (2025–2026 report): ~**87%** of surveyed manufacturing MSMEs keep digital stock records and ~**86%** use UPI—confirming basic digital readiness exists for business transactions, yet *shop-floor operational data* remains lagging relative to commercial digitization.
   - **Academic / Industry literature:** Manufacturing systems literature documents isolated MES/OEE, CMMS, and QMS silos hindering closed-loop decisions (e.g., Pietsch et al., 2024, *JMMP*, DOI: [10.3390/jmmp8060277](https://doi.org/10.3390/jmmp8060277); Chauhan, Singh & Luthra, 2021, *Journal of Cleaner Production*, DOI: [10.1016/j.jclepro.2020.124809](https://doi.org/10.1016/j.jclepro.2020.124809)).
   - *Data caveat:* No single official Government of India dataset measures exact hours lost per week due solely to spreadsheet fragmentation—we do **not** invent a figure here.
5. **Business consequences:** Slow root-cause diagnosis, repeated failures, manual reconciliation effort, and inability to verify whether a repair actually restored output/quality.
6. **Affected industries:** Discrete automotive suppliers, precision machining, assembly units, packaging, batch processing.

### Problem 3: Capital Constraints, Credit Gap & Digital Skills Shortage
1. **What exactly is the problem?** MSMEs face thin margins, limited term credit for technology upgrades, and acute shortages of multi-skilled engineers/technicians capable of deploying and maintaining complex enterprise software or IT/OT stacks.
2. **Who experiences it?** MSME owners (CapEx/ROI anxiety), plant managers (hiring/retention), HR/supervisors (training gaps).
3. **Frequency & severity:** Chronic structural constraint governing every software/hardware purchase decision.
4. **Evidence:**
   - **SIDBI** (2025–2026 report): Estimated addressable MSME credit gap of **₹29.2 lakh crore** (potential credit demand **₹127 lakh crore** vs formally serviceable **₹96.8 lakh crore** and current supply **₹67.6 lakh crore**). Over half of surveyed manufacturing enterprises report difficulty recruiting/retaining skilled workers.
   - **NITI Aayog** (*Enhancing MSMEs Competitiveness in India*, May 2, 2025, with Institute for Competitiveness; [PIB](https://www.pib.gov.in)): Notes formal credit rose (micro/small from 14%→20%, medium 4%→9% between 2020–2024) yet a large unmet gap persists; examines automotive, textiles, chemicals, and food processing.
   - **Luthra & Mangla** (2018), *Process Safety and Environmental Protection*, DOI: [10.1016/j.psep.2018.04.018](https://doi.org/10.1016/j.psep.2018.04.018): Evaluates financial, infrastructure, and skill barriers in emerging-economy manufacturing.
5. **Business consequences:** Pilot paralysis ("PoC purgatory"), avoidance of enterprise MES/EAM subscriptions, continued reliance on reactive firefighting.
6. **Affected industries:** Broadly cross-sector across Indian MSMEs (especially micro and small tiers).

### Problem 4: Reactive Maintenance, Unplanned Downtime & Quality Drift (Auto Components)
1. **What exactly is the problem?** Many smaller automotive component suppliers operate in a run-to-failure mode with informal whiteboard/paper downtime tracking, long setup/changeover times, and operator-dependent quality rather than structured TPM/SPC/traceability.
2. **Who experiences it?** Maintenance engineers (constant firefighting, sparse spare parts history), production supervisors (line stops), OEM/Tier-1 quality auditors.
3. **Frequency & severity:** High operational impact; directly depresses Availability, Performance, and Quality (OEE) and triggers OEM delivery/rejection penalties.
4. **Evidence:**
   - **ACMA** ([acma.in](https://www.acma.in)) cluster TPM/ZED initiatives specifically exist to move Tier-2/Tier-3 Indian automotive suppliers toward structured preventive maintenance, quality discipline (Zero Defect, Zero Effect), and skill building.
   - *Data caveat:* Secondary industry blogs frequently cite "45–60% MSME OEE" without linking to a primary audited census dataset. We treat that range strictly as **unverified anecdotal benchmark context**, *not* a confirmed national statistic.
5. **Business consequences:** Missed delivery schedules, elevated scrap/rework cost, elevated MTTR, lost Tier-1 contracts.
6. **Affected industries:** Automotive Tier-2/Tier-3 component suppliers (machining, stamping, forging, injection moulding, die-casting).

### Problem 5: High Energy Cost Exposure Without Production-Linked Visibility
1. **What exactly is the problem?** Energy is a major production cost driver in Indian manufacturing clusters, yet units typically inspect only a monthly utility bill—missing machine-level idle draw, peak-load spikes, and energy wasted per rejected part.
2. **Who experiences it?** Factory owners (margin erosion), plant utility/maintenance engineers (identifying wasteful equipment).
3. **Frequency & severity:** Continuous cost leakage every operating shift.
4. **Evidence:**
   - **Bureau of Energy Efficiency (BEE) & GEF-UNIDO-BEE** ([beeindia.gov.in](https://www.beeindia.gov.in)): Documents that energy accounts for **20%–30% of overall production costs** in energy-intensive MSME clusters across India's 200+ industrial clusters (metal processing, secondary steel, foundry, glass, ceramics, food).
   - **Ministry of Power / BEE — ADEETIE Scheme** (launched July 2025; [PIB](https://www.pib.gov.in)): **₹1,000 crore** outlay providing **5% interest subvention** (Micro/Small) and **3%** (Medium) on energy-efficiency loans plus Investment Grade Energy Audits (IGEA) and post-implementation Monitoring & Verification (M&V).
5. **Business consequences:** Direct profit-margin erosion, inability to benchmark efficiency per good unit (`kWh / good unit`), missed decarbonization/export buyer expectations.
6. **Affected industries:** Foundries, forging, secondary steel, machining, plastics, chemicals, food processing, ceramics, glass.

### Problem 6: Lack of Trust / Explainability in Automated Anomaly Alerts
1. **What exactly is the problem?** Purely black-box AI anomaly scores tell engineers *that* something looks unusual without explaining *which signal shifted, by how much, against which baseline, or what operational action matches it*.
2. **Who experiences it?** Maintenance engineers and floor supervisors who ignore alerts they cannot verify or interpret.
3. **Frequency & severity:** Major barrier whenever digital monitoring tools move from demo dashboards to daily maintenance decisions.
4. **Evidence:**
   - **Pietsch, Matthes, Wieland, Ihlenfeldt & Munkelt (2024)**, *Journal of Manufacturing and Materials Processing* (MDPI), DOI: [10.3390/jmmp8060277](https://doi.org/10.3390/jmmp8060277): Scoping review of industrial manufacturing Root Cause Analysis (RCA) concludes that **lack of explainability** is a primary barrier to adopting data-driven/AI RCA, recommending **hybrid approaches** combining domain heuristics with transparent data-driven analytics.
5. **Business consequences:** Alert fatigue, ignored dashboards, wasted technician inspections.
6. **Affected industries:** Any factory adopting condition monitoring or automated anomaly detection.

---

## Phase 2 — Competitor & Existing Technology Landscape

> **Explicit Rule:** Every capability below **already exists** in the market. PlantPulse does **not** claim to have invented OEE, CMMS, MES, IIoT connectivity, energy monitoring, or anomaly detection.

| Solution | Primary Purpose | Key Existing Features | Target Customers | Tech Capabilities | Verifiable Pricing / Accessibility | Solves Effectively |
| --- | --- | --- | --- | --- | --- | --- |
| **Siemens Opcenter Execution / Opcenter X** ([siemens.com](https://www.siemens.com)) | Enterprise MES / MOM bridging ERP & shop floor | Routing/WIP, genealogy/traceability, closed-loop quality/SPC, OEE, APS integration, PLM sync (Teamcenter) | Mid-market to global enterprises (auto, aero, pharma, electronics) | OPC UA, MQTT, on-prem/hybrid/K8s, SaaS (*Opcenter X*) | Enterprise quote-based (AWS Marketplace discrete starter bundles reported ~USD \$88k for ~20 users). *Opcenter X* SaaS essentials reported from ~USD \$99–\$433+/mo scaling by modules/HA. | Full regulated, multi-plant MES + closed-loop quality |
| **IBM Maximo Application Suite (MAS)** ([ibm.com](https://www.ibm.com)) | Enterprise Asset Management (EAM), monitoring & predictive maintenance | Work orders/CMMS (*Manage*), IoT ingestion (*Monitor*), AI failure prediction (*Health/Predict*), mobile technician apps, MRO spares | Asset-intensive large enterprises (manufacturing, utilities, oil & gas, pharma) | Red Hat OpenShift, IBM SaaS, IoT/AI APIs | Credit-based **AppPoints** pool. Essentials bundles reported under ~USD \$40k/yr (~25 users); full enterprise commonly mid-to-high 6 figures USD. | Complex enterprise reliability, compliance & asset lifecycle |
| **PTC ThingWorx + Kepware** ([ptc.com](https://www.ptc.com)) *(Divestiture to TPG affiliate completed **March 16, 2026**)* | IIoT platform, digital twins & PLC connectivity layer | Multi-vendor PLC drivers (Kepware: OPC UA, Modbus, Fanuc, Siemens), asset modeling, low-code mashups, RTPPM/OEE, Asset Advisor | Mid-to-large discrete/process manufacturers, system integrators | On-prem/cloud, REST, MQTT, OPC UA, Vuforia AR ecosystem | Quote-based. Industry reports cite Foundation ~USD \$50k–\$150k+/yr, modules +\$30k–\$100k/yr, named users +\$1k–\$3k/yr, Kepware licensed separately by drivers/connections. | Connecting heterogeneous multi-vendor industrial PLCs at scale |
| **Microsoft for Manufacturing** (Azure IoT Operations + Fabric) ([microsoft.com](https://www.microsoft.com)) | Edge-to-cloud OT/IT architecture & unified analytics overlay | Azure Arc K8s MQTT broker, Device Registry, OneLake, Real-Time Intelligence/KQL, Spark, embedded Power BI, Dynamics 365 blueprints | Mid-market to global enterprises standardizing on Azure/M365 | MQTT, OPC UA, K8s edge, F-SKU cloud analytics, Power BI | Pay-as-you-go metering: Azure IoT Operations per K8s node + Device Registry asset hours; Fabric F-SKUs (F2–F2048+, F64+ for free viewers); OneLake GB storage. Requires heavy cloud/data engineering. | Enterprise-scale unified IT/OT data lake & BI |
| **MaintainX** ([getmaintainx.com](https://www.getmaintainx.com)) | Mobile-first CMMS & preventive maintenance | Work orders, checklists/SOPs, meter-based PM, parts inventory, POs, REST API, requester portal | SMB to enterprise maintenance teams | Cloud SaaS, mobile iOS/Android, Enterprise IoT/API integrations | Publicly listed: Basic \$0, Essential **\$20/user/mo** annual (\$25 monthly), Premium **\$65/user/mo** annual (\$75 monthly), Enterprise custom. (USD per-seat scales steeply for Indian floor teams.) | Fast, intuitive mobile CMMS execution |
| **Guidewheel / Infinite Uptime / Altizon Datonis / Maxbyte** | Focused IIoT / OEE / predictive maintenance SaaS (+ hardware) | Power-cord clip-on heartbeat monitoring (*Guidewheel*); vibration sensors + diagnostics (*Infinite Uptime*); modular OEE IIoT (*Datonis*, *ByteFactory*) | Mid-market & progressive SMBs (India + global) | Non-invasive edge sensors, cloud SaaS, per-machine subscriptions | Quote-based (no public flat pricing). Typically combines upfront sensor/gateway hardware + recurring per-machine SaaS fee. | Fast retrofit monitoring for specific machines/bottlenecks |
| **Open-Source Stack: ERPNext / ThingsBoard CE / Node-RED / Grafana / Atlas CMMS** | Low/zero-license-cost building blocks | ERP/BOM/basic job cards (*ERPNext*); IoT telemetry & rule engine (*ThingsBoard CE*); OT/IT flows (*Node-RED*); time-series charts (*Grafana*); self-hosted work orders (*Atlas CMMS* / *openMAINT*) | Budget-conscious SMEs with internal IT or implementation partners | Self-hosted Docker/Linux, PostgreSQL/TimescaleDB, MQTT, REST | Software license **₹0** (OSS). *However*, ERPNext India implementation typically **₹60k–₹5L+** + **₹30k–₹1.2L/yr** AMC; ThingsBoard Cloud starts **\$49/mo** (50 devices) to **\$399/mo** (500 devices). | Avoiding SaaS licensing lock-in when technical integrator is available |

---

## Phase 3 — Gap Validation (Testing Hypotheses Honestly)

| Hypothesis | Verdict | Evidence & Existing Solutions | What Remains Underserved | Who Benefits & Student Prototype Feasibility |
| --- | --- | --- | --- | --- |
| **H1: Legacy machine integration difficulty** | **Partially Supported (Hardware Rejected from MVP Scope)** | SIDBI (`28.8%` manual, `47.3%` semi-auto), NITI (`82%` no AI/IoT), CMTI/IISc retrofit centres. **Solved by:** Kepware, Node-RED, Guidewheel, CMTI kits. | Software onboarding path that accepts **mixed CSV/Excel shift logs AND structured live/MQTT feeds** without PLC hardware on Day 1. | Small factories starting digitization gradually. **Feasible (software side only):** Multi-source CSV + validated API/simulated telemetry ingestion into one schema. *Do NOT claim hardware retrofitting.* |
| **H2: Data fragmentation across Production, Maintenance & Quality** | **Strongly Supported — Primary Wedge** | SIDBI digital-record lag vs UPI, Pietsch et al. (2024), enterprise suites bundle these at high cost (Opcenter, Maximo), while open-source requires stitching 3–4 separate tools (ThingsBoard + Grafana + Atlas CMMS + ERPNext). | **One lightweight, pre-integrated operational schema** linking Machine → Shift/Run → OEE Losses → Quality Defects → Energy → Maintenance Work Orders with zero multi-tool glue. | Production manager, maintenance engineer, quality lead, owner in 10–100 machine MSMEs. **High feasibility** in a clean React + FastAPI + PostgreSQL MVP. |
| **H3: Affordability & implementation barriers for MSMEs** | **Strongly Supported (Contextual Constraint)** | SIDBI `₹29.2L Cr` credit gap; enterprise suites cost \$40k–\$150k+/yr; MaintainX Premium \$65/user/mo; ERPNext implementation ₹60k–₹5L+. | Self-hostable, Dockerized, zero-license-cost starter platform with sane defaults out of the box (no consultant required to see first shift KPIs). | Cash-constrained MSME owners & engineering teams. **Feasible** as a Docker-ready open-source MVP *(note: hosting/hardware/training still cost money in production)*. |
| **H4: Lack of explainable operational recommendations** | **Partially Supported (Rule + Stat Only)** | Pietsch et al. (2024, `jmmp8060277`) highlights XAI need; IBM/Siemens/MaintainX add black-box/LLM copilots at enterprise tiers. | **Transparent, auditable rule + statistical diagnostics** showing *exact math* (e.g., threshold breach, rolling baseline z-score, correlated scrap/energy/downtime events, missing-data warning). | Maintenance engineers & shift leads skeptical of opaque scores. **High feasibility** using transparent Pandas/NumPy/SQL statistical rules—*zero fake ML claims*. |
| **H5: Disconnect between anomalies and maintenance workflows** | **Strongly Supported — Core Workflow** | Monitoring dashboards (Grafana/ThingsBoard) stop at alerts; CMMS tools stop at tickets. Research emphasizes linking condition events directly to prioritized work orders and post-repair validation. | **Closed-loop lifecycle:** Anomaly → Triage → Auto-prefilled Work Order (with snapshot evidence) → Technician Resolution & Root Cause Code → MTTR & Post-Fix OEE Recovery check. | Maintenance leads & plant managers tracking recurring faults. **High feasibility** and strongly differentiates MVP from a static BI dashboard. |
| **H6: Energy visibility linked to production output** | **Supported (Focused Sub-Module)** | BEE (`20%–30%` energy cost share), July 2025 `₹1,000 Cr` **ADEETIE** scheme requiring M&V audits. Monthly bills hide idle draw & scrap energy waste. | Simple **kWh per good unit**, **idle power waste indicator**, and energy-anomaly alerts linked to machine state—not a bloated enterprise EMS. | Factory owners & utility engineers. **High feasibility** directly in SQL/API calculations from imported/simulated meter logs. |

### Rejected / Out-of-Scope Claims (Honesty Check)
- **REJECTED:** Claiming PlantPulse has "AI Predictive Maintenance that predicts breakdowns accurately." *(We have no real labeled run-to-failure factory dataset; unvalidated ML predictions would violate engineering integrity.)*
- **REJECTED:** Claiming to invent OEE monitoring, CMMS, energy analytics, or a Unified Namespace.
- **REJECTED:** Building custom PLC drivers (Modbus/S7/Fanuc) or physical sensor firmware in this software MVP. *(Already solved by Node-RED, Kepware, and CMTI/Guidewheel hardware.)*

---

## Phase 4 — Project Decision Report

### 1. Problem Statement
Small and medium Indian discrete manufacturers—particularly Tier-2/Tier-3 automotive component suppliers—frequently operate mixed legacy/semi-automated lines where production, downtime, quality rejection, energy usage, and maintenance logs live in fragmented spreadsheets or paper registers. Enterprise suites (Siemens Opcenter, IBM Maximo, PTC ThingWorx, Microsoft Fabric) solve these challenges well but carry prohibitive licensing, cloud-engineering, or implementation costs for smaller units, while composing separate open-source tools (ThingsBoard + Grafana + Atlas CMMS + ERPNext) requires scarce IT/OT integration talent.

### 2. Evidence & Source Links
- **NITI Aayog** (*Designing a Policy for Medium Enterprises*, May 2025; *Enhancing MSMEs Competitiveness in India*, May 2, 2025) — via [PIB](https://www.pib.gov.in) / [NITI Aayog](https://www.niti.gov.in)
- **SIDBI** (*Indian MSMEs at the Next Frontier: Scaling Capabilities, Competitiveness and Growth*, 2025–2026) — [SIDBI](https://www.sidbi.in)
- **Ministry of Heavy Industries — SAMARTH Udyog Bharat 4.0** — [SAMARTH Udyog](https://www.samarthudyog-i40.in), [C4i4 Lab Pune](https://www.c4i4.org), [CMTI](https://www.cmti.res.in), [IISc](https://www.iisc.ac.in)
- **Bureau of Energy Efficiency (BEE) & ADEETIE Scheme (July 2025)** — [BEE](https://www.beeindia.gov.in) / [PIB](https://www.pib.gov.in)
- **ACMA (Automotive Component Manufacturers Association of India)** — [ACMA](https://www.acma.in)
- **Peer-Reviewed Papers:**
  - Kamble, Gunasekaran & Sharma (2018), *Computers in Industry* — [DOI: 10.1016/j.compind.2018.06.004](https://doi.org/10.1016/j.compind.2018.06.004)
  - Luthra & Mangla (2018), *Process Safety & Environmental Protection* — [DOI: 10.1016/j.psep.2018.04.018](https://doi.org/10.1016/j.psep.2018.04.018)
  - Mittal et al. (2018), *Journal of Manufacturing Systems* — [DOI: 10.1016/j.jmsy.2018.10.005](https://doi.org/10.1016/j.jmsy.2018.10.005)
  - Chauhan, Singh & Luthra (2021), *Journal of Cleaner Production* — [DOI: 10.1016/j.jclepro.2020.124809](https://doi.org/10.1016/j.jclepro.2020.124809)
  - Pietsch et al. (2024), *Journal of Manufacturing & Materials Processing* — [DOI: 10.3390/jmmp8060277](https://doi.org/10.3390/jmmp8060277)
- **Competitor Sources:** [Siemens](https://www.siemens.com), [IBM](https://www.ibm.com), [PTC](https://www.ptc.com) (TPG divestiture completed Mar 16, 2026), [Microsoft](https://www.microsoft.com), [MaintainX](https://www.getmaintainx.com), [ThingsBoard](https://thingsboard.io), [Guidewheel](https://www.guidewheel.com), [Atlas CMMS](https://github.com/Grashjs/cmms) / [openMAINT](https://www.openmaint.org)

### 3. Target Users
1. **Factory Owner / Plant Head** — wants shift-level OEE, top downtime/defect losses, energy cost per good unit, and overdue maintenance risk in one glance.
2. **Production Manager / Shift Supervisor** — imports/validates shift runs, tracks Availability/Performance/Quality losses, investigates bottlenecks.
3. **Maintenance Engineer** — triages explainable anomalies, accepts/executes work orders, logs root cause codes & spare parts, monitors MTTR/MTBF and recurrence.
4. **Quality Inspector** — logs/analyzes defect codes, scrap/rework trends correlated to machine, shift, and recent maintenance events.

### 4. Competitor Comparison
*(See full Phase 2 matrix above.)*

### 5. Features Already Available in the Market (Not Claimed as New)
OEE calculation, machine status monitoring, CMMS work orders, preventive maintenance schedules, quality/defect Pareto charts, energy kWh dashboards, MQTT/OPC UA ingestion, statistical/AI anomaly detection, and RBAC.

### 6. Verified / Partially Supported Gaps
- Pre-integrated **single relational schema** uniting Production/OEE + Quality + Energy + Maintenance Work Orders for MSMEs without stitching 3–4 OSS tools.
- **Low-friction dual-mode onboarding** (CSV/Excel shift logs for non-connected legacy machines + structured API/MQTT telemetry for connected ones).
- **Transparent, auditable rule + statistical diagnostics** (exact math & context, zero black-box claims).
- **Closed-loop Anomaly → Work Order → Resolution → Post-Fix Verification.**

### 7. Proposed Differentiation
*Modest, honest, engineering-grounded differentiation:*
**PlantPulse is an open-source, self-hostable, single-stack Operations Intelligence MVP purpose-built for brownfield Indian discrete MSMEs**, combining (a) CSV-first legacy onboarding alongside live/simulated API ingestion, (b) unified cross-domain KPIs (linking OEE, scrap, kWh/good unit, and maintenance history), (c) human-readable diagnostic explanations with explicit data-completeness flags, and (d) a closed-loop maintenance workflow in one cohesive interface.

### 8. Functional Requirements (MVP)
- **FR1 — Auth & Role-Based Access:** JWT authentication with roles (`owner`, `production_manager`, `maintenance_engineer`, `quality_inspector`).
- **FR2 — Plant & Asset Registry:** Plants, lines, machines (with `data_source_type`: `manual_csv`, `simulated_stream`, `api_gateway` and `is_simulated` flag), ideal cycle time, rated kW.
- **FR3 — Validated Data Import (Brownfield Ready):** CSV upload + schema preview + row-level error reporting for shift production runs, downtime events, quality defects, and energy readings; plus a labeled *Simulated Plant Data Generator* (`SIMULATED` badge everywhere).
- **FR4 — Real KPI Computation Engine:** Server-side OEE (`Availability × Performance × Quality`), downtime Pareto, First Pass Yield / defect rate, MTTR, MTBF, Specific Energy Consumption (`kWh / good unit`), idle energy share — all computed from DB rows, never hardcoded.
- **FR5 — Explainable Anomaly Engine:** Deterministic rules + rolling statistical baselines (e.g., IQR / z-score on cycle time, defect rate, energy per unit, repeated short stops). Every alert displays: *rule/baseline triggered, exact observed vs expected value, correlated shift/quality/energy signals, suggested inspection check, and data-quality indicator.*
- **FR6 — Closed-Loop Maintenance Workflow:** Convert any anomaly (or manual report) into a Work Order (`open → assigned → in_progress → resolved → verified`) with priority, assignee, root-cause code, downtime link, spare-part notes, resolution summary, and post-fix OEE comparison note.
- **FR7 — Management Reporting & Export:** Filtered shift/date-range summaries, CSV export, and clean SQL reporting views ready for optional Power BI / Power Query / DAX connection.

### 9. Non-Functional Requirements
- **Transparency:** Every simulated record carries `is_simulated = true` in DB/API and renders a visible UI badge.
- **Security:** Password hashing (bcrypt/Argon2), parameterized ORM queries, JWT expiry, strict CORS, RBAC enforced server-side, `.env.example` (zero secrets committed).
- **Reliability & UX:** Loading skeletons, empty states with CSV-import/seed CTAs, structured validation errors, responsive desktop/tablet layouts, accessible WCAG contrast on industrial dark theme.
- **Performance:** Indexed PostgreSQL timestamps & foreign keys; paginated tables; server-side aggregations.
- **Maintainability:** Modular FastAPI routers/services, strict TypeScript types, Pydantic validation, automated pytest + frontend build/typecheck checks.

### 10. Technical Feasibility
**High.** A single developer can build, containerize, test, and document this full MVP cleanly without requiring industrial hardware, paid cloud credits, or unobtainable real factory datasets.

### 11. Risks & Limitations
| Risk | Mitigation |
| --- | --- |
| Simulated data mistaken for real telemetry | Persistent `SIMULATED` badges across UI, API payload flag, README disclaimer |
| Overbuilding too many enterprise modules | Enforce Phase 5 strict MVP scope; defer OPC UA/PLC drivers & black-box ML |
| Threshold false positives in rule engine | Configurable per-machine thresholds + minimum sample-size guard + human triage step |
| No real factory validation yet | Clearly state MVP is *research-backed and simulation-validated*, not field-piloted; list pilot validation as Phase 11 roadmap |

### 12. Final Decision
> **DECISION: `CONDITIONAL BUILD`**  
> Proceed to Phase 5–10 **only** under the narrowed, honest scope above: **Unified Shop-Floor Operations + Closed-Loop Maintenance + Energy-per-Good-Unit MVP** for brownfield discrete MSMEs, using transparent statistical/rule diagnostics and explicit `SIMULATED` data labeling.

---

## Phase 5 — PlantPulse Proposed Product Scope (Pruned to Validated Needs)

### Included in MVP (Directly Tied to Validated Problems)
1. **Factory Overview** — Shift/date KPIs (OEE, output vs target, active anomalies, open/overdue WOs, kWh/good unit), machine status grid, top loss drivers. *(Solves P2, P4, P5)*
2. **Machines & Asset Detail** — Machine metadata, source mode (`SIMULATED` / `CSV`), live/historical state timeline, cycle time & energy trends, linked defects & maintenance history. *(Solves P1, P2)*
3. **Production & OEE Performance** — Availability / Performance / Quality waterfall & breakdown, shift comparisons, downtime Pareto by reason code. *(Solves P2, P4)*
4. **Quality & Defect Analytics** — Defect Pareto by code, scrap/rework trends correlated to machine/shift/downtime, batch/lot notes. *(Solves P2, P4)*
5. **Energy Efficiency** — Total kWh, `kWh / good unit`, idle vs running energy draw, machine energy ranking, threshold alerts (aligned to BEE/ADEETIE logic). *(Solves P5)*
6. **Explainable Anomalies & Maintenance Workflow (CMMS-lite)** — Diagnostic alert inbox (with exact math & evidence snapshot) → one-click Create Work Order → status pipeline → root-cause closure → MTTR/MTBF & recurrence metrics. *(Solves P2, P4, P6)*
7. **Data Import & Management Reports** — Validated CSV uploader (with sample template download + row error table), simulated data generator toggle, filtered CSV/SQL-view export (Power BI ready). *(Solves P1, P3)*

### Explicitly Deferred / Not Built in MVP (Avoiding Feature Bloat)
- Native PLC/OPC UA/Modbus industrial drivers *(covered by Node-RED/Kepware; documented as future edge adapter).*
- Black-box Scikit-learn/deep-learning failure prediction *(deferred until real labeled run-to-failure datasets exist).*
- Full ERP/Inventory/Procurement/HR/Payroll *(covered by ERPNext).*
- AR work instructions, multi-tenant billing, Grafana duplication.

---

## Phase 6 — Technology Selection (With Learning Rationale)

| Layer | Selected Tech | Why Needed & Problem Solved | Where Used | What You Will Learn (Portfolio Value) |
| --- | --- | --- | --- | --- |
| **Frontend** | **React + TypeScript + Vite + Tailwind CSS + Recharts + Lucide** | Type-safe, fast industrial SPA with clean data tables, dark-theme design tokens, responsive desktop/tablet UI, and sharp accessible charts (no decorative bloat). | All UI views, filters, import preview, Kanban/list work orders, charts | Component architecture, strict TypeScript API contracts, industrial UI/UX hierarchy, state/error handling |
| **Backend** | **Python + FastAPI + Pydantic + SQLAlchemy 2.0** | Clean async REST API, automatic OpenAPI/Swagger docs, strong request/CSV validation, native fit with Pandas/NumPy data calculations. | Auth/RBAC, CSV validation, KPI engine, explainable anomaly engine, CMMS workflow APIs | Clean layered API design (routers/services/models/schemas), RBAC, OpenAPI contracts |
| **Database** | **PostgreSQL** *(with SQLite fallback note? No—prefer PostgreSQL via Docker, optionally check local availability during Phase 7)* | Relational integrity across Machines → Runs → Downtime → Defects → Energy → Anomalies → Work Orders, plus indexed time-range queries & Power BI-friendly SQL views. | Primary datastore & reporting views | Relational schema normalization, ER modeling, indexing, SQL aggregations & window functions |
| **Analytics** | **Pandas + NumPy** | Reliable CSV ingestion/cleaning, batch OEE/energy calculations, rolling baselines, IQR/z-score anomaly detection without fragile nested loops. | Import pipeline & anomaly/KPI computation services | Vectorized data transformation, missing-data guards, transparent statistical diagnostics |
| **BI (Optional Integration)** | **PostgreSQL Reporting Views (Power BI / Power Query / DAX ready)** | Lets plant owners connect Power BI Desktop directly without forcing redundant dashboards inside the web app. | Read-only SQL views + documented DAX measures (`OEE`, `MTTR`, `kWh/Good Unit`) | Dimensional modeling (star-schema views) & BI handoff architecture |
| **Industrial Connectivity (Boundary)** | **Simulated Telemetry + REST Ingest Schema** *(MQTT/Node-RED optional Phase 11 adapter)* | Keeps MVP runnable on any laptop without hardware while preserving a clean topic/payload contract compatible with MQTT/Node-RED later. | Telemetry endpoint & labeled seed generator | Designing OT/IT-ready ingestion schemas (UNS-inspired asset hierarchy) without overengineering |
| **Engineering & Ops** | **Docker Compose + Pytest + GitHub Actions** | Reproducible zero-license self-hosting for MSMEs & recruiters, automated API/KPI/validation tests, CI checks on push. | Local dev, reproducible demo, test suite, CI workflow | Containerization, automated testing, CI pipelines, portfolio-ready engineering hygiene |

> **Why we intentionally skipped for MVP:**  
> - **Scikit-learn:** Deferred until real run-to-failure factory data is available (transparent statistical rules beat unvalidated ML).  
> - **Grafana:** Redundant alongside our purpose-built React industrial UI + Power BI SQL views.  
> - **Kubernetes / Kafka / Microservices:** Massive overengineering for a 10–100 machine MSME target.

---

## Next Step (Checkpoint Before Coding)

Please review this report and confirm:
1. Do you approve the **`CONDITIONAL BUILD`** scope (Unified Shop-Floor Operations + Closed-Loop Maintenance + Energy-per-Good-Unit MVP, with transparent rule/statistical diagnostics and `SIMULATED` labeling)?
2. Should I build **PostgreSQL + Docker Compose** as primary (and check if Docker/PostgreSQL is installed locally first, falling back gracefully only if you ask), creating the project at `C:\Users\SHREE\.gemini\antigravity\scratch\plantpulse`?
3. Are you happy with the **dark industrial UI theme** (slate/charcoal surfaces, crisp amber/teal/red semantic status colors, zero purple gradients or glow spam)?
4. Once confirmed, I will share a concise Phase 7 implementation blueprint (architecture + DB ER schema + teaching milestones) and build **PlantPulse** step-by-step while explaining every architectural decision, testing thoroughly, and producing GitHub-ready docs!

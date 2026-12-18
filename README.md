<h1 align="center">Phantom Radar</h1>

<p align="center"><b>Find the products your system says are on the shelf but your customers can't buy.</b></p>

<p align="center">ZENITH '26 · Retail · RT-01 "Phantom Stock-Out Detector" · Team Trailblazers, MLRIT Hyderabad</p>

> [!NOTE]
> **Status (v4, final).** This repository starts as the **specification** the build follows. Spec files: `README.md`, `RULES.md`, `PROMPT.md` at the root; `docs/ARCHITECTURE.md`, `docs/CI.md`, `docs/SETUP.md`. Items marked **[Target]** are design commitments, not claims that they already work. No metric (precision, recall, rupees, latency, FPS, Lighthouse) may appear in this repo unless a command listed in `docs/EVIDENCE.md` produced it, on the dataset named next to it. Results on synthetic data are always labelled *synthetic*.

## At a glance

| | |
|---|---|
| **Problem** | Inventory says a SKU is in stock, the shelf is empty, nobody notices. Managers can check at most 20 SKUs per store per day |
| **Output** | A ranked daily list (store, SKU, score, one-line reason), a sales-vs-stock chart, annual rupees recovered with the arithmetic |
| **Idea** | A causal hidden-state detector, plus routing (chain-wide vs one store), onset and cause hypotheses, a blind-spot map, and a verify-and-fix loop |
| **Stack** | Next.js + React Three Fiber + Lenis/GSAP (web) · FastAPI + NumPy/pandas + DuckDB (server) · SQLite locally, Supabase Postgres in the cloud step |
| **Security** | Argon2id, server-side sessions, invite-only sign-up, per-store data scoping, row-level security after the cloud step, audit log |
| **Look** | Bright, colourful, retail-native 3D scroll story ("The Shadow Shelf"), no dark neon, no purple gradients. Quality bar and budgets in §7.9 |
| **Architecture** | [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md): context, containers, data, engine, security, ML decision, deployment options |
| **Build files** | [`PROMPT.md`](PROMPT.md) (ordered build prompts, each with a ROLE, tasks, gate and report) · [`RULES.md`](RULES.md) (standing rules for the coding agent) |
| **CI** | [`docs/CI.md`](docs/CI.md): pinned, linted GitHub Actions workflow; "green" means the required check `ci-green` on GitHub; `make ci-full` reproduces it locally |

## Contents

- [1. The problem in one minute](#1-the-problem-in-one-minute)
  - [Why a plain "no sales for N days" rule fails](#why-a-plain-no-sales-for-n-days-rule-fails)
- [2. What makes this useful and different](#2-what-makes-this-useful-and-different)
  - [2.1 Innovation pillars](#21-innovation-pillars)
  - [2.2 Engineering differentiators](#22-engineering-differentiators)
- [3. Product scope](#3-product-scope)
  - [3.1 Users, roles and how people get access](#31-users-roles-and-how-people-get-access)
  - [3.2 Screens](#32-screens)
  - [3.3 Required deliverables mapped](#33-required-deliverables-mapped)
- [4. The detection engine (specification)](#4-the-detection-engine-specification)
  - [4.1 Hard invariants (each has an automated test)](#41-hard-invariants-each-has-an-automated-test)
  - [4.2 Edge cases the engine and ingest must handle](#42-edge-cases-the-engine-and-ingest-must-handle)
  - [4.3 Evaluation harness](#43-evaluation-harness)
  - [4.4 Insight layers (pillars P1–P5)](#44-insight-layers-pillars-p1p5)
- [5. Architecture](#5-architecture)
  - [5.0 Build phases (read this first)](#50-build-phases-read-this-first)
  - [5.1 Fixed tech stack (do not substitute)](#51-fixed-tech-stack-do-not-substitute)
  - [5.1.1 Free-tier facts](#511-free-tier-facts)
  - [5.2 System diagram](#52-system-diagram)
  - [5.3 Backend layering (arrows point inward only)](#53-backend-layering-arrows-point-inward-only)
  - [5.4 Repository layout](#54-repository-layout)
  - [5.5 Extensibility (for the surprise on-site challenge)](#55-extensibility-for-the-surprise-on-site-challenge)
- [6. Security design](#6-security-design)
  - [6.1 Threat model summary (STRIDE)](#61-threat-model-summary-stride)
  - [6.2 Controls](#62-controls)
  - [6.3 What we will not claim](#63-what-we-will-not-claim)
  - [6.4 Self-challenge review](#64-self-challenge-review)
- [7. Frontend design: "The Shadow Shelf"](#7-frontend-design-the-shadow-shelf)
  - [7.1 Concept](#71-concept)
  - [7.2 Anti-"AI slop" rules](#72-anti-ai-slop-rules)
  - [7.3 Colour system](#73-colour-system)
  - [7.4 Typography and iconography](#74-typography-and-iconography)
  - [7.5 Scroll story (public landing)](#75-scroll-story-public-landing)
    - [7.5.1 Act sheet](#751-act-sheet)
  - [7.6 Pages and in-app 3D](#76-pages-and-in-app-3d)
  - [7.7 References (technique study)](#77-references-technique-study)
  - [7.8 Performance and accessibility rules](#78-performance-and-accessibility-rules)
  - [7.9 3D quality bar and budgets](#79-3d-quality-bar-and-budgets)
- [8. Data flow and daily operation](#8-data-flow-and-daily-operation)
- [9. Quality gates (what an automated code evaluator will look for)](#9-quality-gates-what-an-automated-code-evaluator-will-look-for)
  - [9.1 Continuous integration](#91-continuous-integration)
- [10. Setup and run](#10-setup-and-run)
- [11. Plan for the 36-hour event](#11-plan-for-the-36-hour-event)
  - [Jury Q&A topics](#jury-qa-topics)
- [12. Honesty and AI-use declaration](#12-honesty-and-ai-use-declaration)
- [13. Team](#13-team)
- [14. Licence](#14-licence)

---

## 1. The problem in one minute

A store's inventory system says SKU X has 6 units. The shelf is empty. The system therefore never reorders it, the customer can't buy it, and nobody notices because the *system* says all is well. Sales quietly stay at zero for weeks.

A store manager can physically check at most **20 SKUs per store per day**. With ~800 SKUs × 25 stores × 18 months of daily data, the job is: **tell each manager which 20 to check this morning, rank them, and explain each in one line.** The score is precision@20 per store-day (plus recall) against hidden labels on ~3% of rows. Stretch: say *what kind* of problem it is (phantom / misplaced / delisted).

### Why a plain "no sales for N days" rule fails

| Trap | What a naive rule does | What Phantom Radar does |
|---|---|---|
| Slow movers | Flags every SKU that sells 1 a week | Models expected demand per SKU-store-weekday; 6 silent days of a 0.2/day item is normal |
| Fast movers | Waits for N days | One silent day of a 15/day item is already suspicious |
| Promotions | Mis-reads promo spikes/troughs | Promo-aware expected demand |
| Genuine stock-outs | Flags `on_hand = 0` | Stock-out days are not evidence of phantom stock |
| Delisted / range change | Flags the whole chain's silent SKU | Chain-wide collapse is demoted and typed as *delisted/range* |
| Closed days / missing rows | Counts them as zero sales | "No record" ≠ "zero". Only recorded days are evidence |
| Weekday pattern | Ignores | Weekday × store-format factors |

---

## 2. What makes this useful and different

### 2.1 Innovation pillars

Most RT-01 entries will output a ranked list and stop. A list is not a solution: managers still do not know *whether it is their problem*, *when and why it started*, *what the system cannot see*, or *what to do after they find it*. Phantom Radar adds five things, each computed from the same sales, stock, promotion and store files.

| # | Pillar | The question it answers | Why a retailer cares | Needs | Honesty limit |
|---|---|---|---|---|---|
| P1 | **Route, don't just rank** (systemic vs local) | Is this one store's shelf, or a chain-wide data problem? | If 9 of 25 stores went silent on the same SKU the same week, no manager can fix it. It goes to a **HQ queue** (one fix covers many stores) and stops consuming store managers' 20 checks | Sales and stock across stores | A chain-wide silence can also be a genuine range change; the type says which is more likely and never states certainty |
| P2 | **When and why** (onset and cause hypothesis) | Roughly when did it go phantom, and what likely caused it? | The fix differs: a receiving-dock error, a mis-shelved/transposed SKU, and unexplained loss need different owners. Onset also gives "lost sales so far" | Stock history (deliveries show as stock increases), optional category | Causes are **hypotheses**. Manager verdicts carry a reason code, so over time the app measures how often each hypothesis was right. Never reported as accuracy before that |
| P3 | **Blind-spot map** (detectability) | Which SKU-store pairs can sales data *never* catch quickly? | A slow mover may need 30+ silent days before it is suspicious. We say so and suggest a cycle-count schedule for those, instead of pretending to see everything | Engine's own days-to-detect | A coverage statement, not a detection claim |
| P4 | **Fix, don't just flag** (closure) | What happens after "yes, the shelf was empty"? | A confirmed phantom corrects the system stock, resets the item, proposes a reorder quantity (stated lead-time assumption), and later checks whether **sales actually resumed**. That turns the rupee estimate into a **measured recovery** on real use | Verdicts and later sales | Measured recovery exists only after real verdicts; until then the figure is labelled "estimated" |
| P5 | **Store health and weekly digest** | Is this store getting better? | Phantom-rate estimate per store, trend, leak profile and blind-spot count in a one-page digest for regional analysts | Outputs of P1–P4 | An estimate, labelled as such |

**Rule:** the organisers score precision@20 on the ranked list. P1–P5 must not lower it. Every pillar that changes ranking (P1's demotion of systemic items) is judged by the backtest ablation on earlier windows and switched on only if it helps or is neutral. The others add information around the list, not inside the scoring path.

### 2.2 Engineering differentiators

1. **An honest score.** Output is a suspicion score. It is presented as a probability only where a labelled sample or verified manager verdicts let us measure calibration with a reliability curve; otherwise it is never described as "8 in 10".
2. **Causal-by-construction.** The list for day *t* may only use data up to *t−1*, enforced by an automated **perturbation test** (change future data → today's list must not change).
3. **Closed loop.** Verdicts correct stock, reset state, record a reason code, and feed later evaluation.
4. **Typology with evidence.** Each item gets a type and a one-line reason from measurable evidence only, never free-text generation.
5. **Two objectives, one engine.** *Benchmark mode* ranks purely by score (what the scorer measures). *Business mode* (only if price/margin exist) ranks by expected rupees per minute of checking.
6. **Honest impact arithmetic.** Annual rupees recovered as a formula with editable assumptions and a Monte-Carlo range.
7. **A real server with a real security boundary.** Managers can only read their own store: scoped data layer from the first build (Phase A), Postgres row-level security after the cloud step (Phase B).
8. **A first impression nobody forgets.** A bright, retail-native scroll-driven 3D story carried into the app, fully usable on a phone (§7).
9. **Machine learning only where it is proven.** An optional learned demand model (no labels needed) is trained offline and switched on only if the backtest shows it beats the statistical model; otherwise the report says "tried, no gain". See `docs/ARCHITECTURE.md` section 9.
10. **Absorbs the surprise on-site challenge.** Detectors, adapters, objectives and views are plug-ins behind registries.

---

## 3. Product scope

### 3.1 Users, roles and how people get access

| Role | Can do | Can see |
|---|---|---|
| `store_manager` | Today's list for **their store**, verify items, store health, fix cards | Only their store(s) |
| `regional_analyst` | Lists, backtests, digests, blind-spot maps | Assigned stores |
| `hq_planner` | HQ systemic queue, cross-store patterns, digests | Aggregates across stores (no store-level verdict detail beyond what the role allows) |
| `admin` | Users, invites, approvals, uploads, config, audit, run jobs | Everything; every action audited |

**Sign-up is real but not open.** The Sign-up page accepts a **single-use invite code** created by an admin (bound to a role and store scope, expiring, stored hashed). A valid code creates the account with exactly that scope. Without a code, the person can submit an **access request** that sits in a pending queue; it grants nothing until an admin approves and assigns scope. There is no email service in Phase A, so **password reset is admin-issued** (one-time link shown to the admin). Nobody can choose their own role or store.

### 3.2 Screens

1. **Landing story** (public): bright, scroll-driven 3D explanation. No retail data.
2. **Login** and **Sign-up** (invite code or access request): designed pages in the same visual language, not default forms.
3. **Command centre**: pick a store; a 3D shelf twin where each slot shows suspicion.
4. **Today's 20**: ranked list with score, type, reason, system stock, onset estimate and a **sales-vs-stock chart** (required deliverable).
5. **Verify mode** (mobile-first): one SKU at a time, big buttons, reason codes, offline queue.
6. **Fix card**: after a confirmed phantom: stock correction, reorder suggestion, recovery tracking.
7. **HQ queue**: systemic issues with affected-store count (pillar P1).
8. **Blind-spot map**: SKU-stores the data cannot catch quickly, with cycle-count suggestions (P3).
9. **Store health and weekly digest** (P5).
10. **Impact**: annual ₹ recovered with arithmetic, ranges, and measured recovery when available.
11. **Model Lab**: backtest, ablation, what each signal contributes.
12. **Admin and data health**: invites, approvals, users, uploads, schema mapping, quality report, audit log.

### 3.3 Required deliverables mapped

| Brief requirement | Where it lives |
|---|---|
| Ranked daily list: store, SKU, confidence, one-line reason | `GET /v1/stores/{id}/daily-list`, Today's 20, CSV export |
| Sales-vs-stock chart view | `GET /v1/stores/{id}/skus/{sku}/timeseries`, detail drawer |
| Annual rupees recovered with arithmetic | Impact screen, `docs/IMPACT.md` |
| Phantom vs misplaced vs delisted (stretch) | `type` field, Typology layer, systemic router |
| ≤ 20 SKUs per store per day | Hard server-side invariant, tested |

---

## 4. The detection engine (specification)

All layers are pure, deterministic, unit-tested functions in `server/engine/` with no web or DB imports. They run in two modes: **incremental** (production: update yesterday's saved state with one new day) and **backtest** (replay history). Both modes must produce identical results on the same data (tested).

```mermaid
flowchart LR
    A[Raw files / API] --> B[L1 Data contract<br/>and quality gates]
    B --> C[L2 Expected demand<br/>per SKU-store-day]
    C --> D[L3 Suspicion filter<br/>two-state posterior]
    D --> E[L4 Evidence features]
    E --> F[L5 Learned re-ranker<br/>optional, gated]
    F --> G[L6 Calibration]
    G --> H[L7 Typology]
    H --> I[L8 Budget optimiser<br/>max 20 per store]
    I --> J[Daily list + reasons]
    J --> K[Manager verdicts]
    K -->|labels, state reset, stock correction| C
    K --> G
```

| Layer | Responsibility | Key rules |
|---|---|---|
| **L1 Data contract** | Validate and normalise every input file into canonical tables | Missing row = *no record*, not zero. Negative sales = returns/error → no evidence. Duplicates, unknown stores/SKUs, future dates, impossible stock are quarantined with a report, never silently fixed |
| **L2 Expected demand** | Expected units per SKU-store-day | Shrinkage of a SKU-store rate toward peer/chain rate; weekday × store-format factor; promo lift; trend; fit only on past data; exclude stock-out and already-suspicious stretches from fitting; negative-binomial dispersion; refit every N days |
| **L3 Suspicion filter** | Posterior that the record is phantom | Two-state hidden model: healthy → phantom with small daily hazard; a sale or a genuine stock-out resets; closed/missing days add only hazard. Output is odds per SKU-store-day |
| **L4 Evidence features** | Explain the score; do not change the ranking unless a rule says so (e.g. chain-drop demotion). Each feature is enabled only if its input columns exist | Days silent (recorded), expected lost units, days of cover (stock ÷ velocity), peer-store sales ratio, chain-wide trend, substitute/sibling SKU uplift, stock "frozen" (on-hand never changes), replenishment gaps, promo overlap |
| **L5 Learned re-ranker** *(Phase C, stretch)* | Re-order candidates using labels | Needs labels we may not have. **Gated**: only active if labels exist **and** it beats the L3 filter on time-split validation. Otherwise OFF. Pairwise/lambda-rank gradient boosting, time-based cross-validation, no random splits |
| **L6 Calibration** *(only with labels or verdicts)* | Make scores true probabilities | Isotonic or Platt on a time-held-out window; calibration error reported. Without labels this layer is off and the output is called a suspicion score |
| **L7 Typology** | `phantom` / `misplaced` / `delisted_or_range` / `demand_drop` / `data_gap` / `insufficient_evidence` | Rule + probability hybrid; every type must cite the evidence that triggered it. *Misplaced* is a hypothesis (no location data): labelled as such in the UI |
| **L8 Budget optimiser** | Choose ≤ 20 per store | Benchmark mode: top-20 by calibrated probability. Business mode (only if price/margin columns exist): maximise expected margin ÷ check minutes with a category-diversity cap. Items below a minimum confidence are **not listed** (an empty slot is honest) |

### 4.1 Hard invariants (each has an automated test)

1. **Causality.** Perturb any data on or after day *t*; the list for day *t* is unchanged.
2. **Budget.** Never more than 20 items per store per day.
3. **Isolation.** A manager token can never return another store's rows (API *and* database level).
4. **Determinism.** Same data + same config + same seed = same list (byte-identical export).
5. **Incremental ≡ backtest.** Daily incremental updates over a period equal a full replay.
6. **No-record handling.** Deleting a row (making it "no record") never increases a phantom score.
7. **Stock-out immunity.** A day with `on_hand ≤ 0` never counts as phantom evidence.

### 4.2 Edge cases the engine and ingest must handle

Store closed / holiday / partial-day trading · new SKU (cold start, too little history → abstain) · SKU delisted or range-reset · seasonal SKUs · very slow movers (physically undetectable → abstain, say so) · bulk buyer one-off spikes · price changes · pack-size changes · returns and negative sales · back-dated corrections and late-arriving files · duplicated or re-sent files (idempotent upsert) · time-zone and date-boundary errors · stock count adjustments by the manager · same SKU verified twice in a day · verdict conflicts between users · store with missing days · label noise · stores with different formats / city tiers · schema column renames between dataset versions.

### 4.3 Evaluation harness

- Local clone of the scoring rule (precision@20 per store-day, recall) behind an adapter; **the organisers' `evaluate.py`, once obtained, is run unmodified** and its output is what we report.
- Rolling-origin backtest, never random splits.
- Baselines always reported next to the model: longest-silence, rate × silence, fixed-7-day.
- Ablation: turn each layer off and report the delta.
- Stress scenarios: chain-wide drops, promo-heavy periods, low-volume stores, missing-data bursts.
- Everything written to `reports/` with the git commit hash and dataset fingerprint.


### 4.4 Insight layers (pillars P1–P5)

These run after typology (L7) and before the budget optimiser (L8). All are pure functions; each is disabled and logged if its inputs are missing.

| Layer | Output | Method (specification) | Edge cases |
|---|---|---|---|
| **I1 Systemic router** | `scope` is `store_local` or `systemic`, with the list of affected stores | For each SKU-day, compare the share of stores whose suspicion is high against the SKU's usual cross-store co-movement; mark systemic when the affected share and duration exceed config thresholds learned on **earlier** windows only. Systemic items leave store lists and enter the HQ queue with a count of affected stores and estimated combined lost units | One SKU legitimately sold in few stores (use stores that stock it); a store that is closed for days; staggered rollouts; promotions ending chain-wide |
| **I2 Onset and cause** | Onset window (earliest plausible, most likely), days since onset, expected units lost since onset, ranked cause hypotheses with evidence | Onset from the hidden-state posterior over the run of recorded silent days (interval, not a point). Cause rules: stock **increase** within a few days before onset and no matching sales → `receiving_or_putaway`; sibling-SKU uplift at onset (only if a category/sibling field exists) → `transposition_or_misshelf`; neither → `unexplained_loss_or_damage`; stock never changes while peers' stock moves → `record_frozen` | Deliveries not visible in the data (then no receiving hypothesis); several events in the window; very short history |
| **I3 Detectability** | `days_to_detect` per SKU-store (days of silence needed to reach the listing threshold), blind-spot flag, suggested cycle-count cadence | From the same demand model: the silent-day count at which the score crosses the floor. SKU-stores above a configured limit are blind spots | Demand re-estimated as SKUs change; promotions; new SKUs |
| **I4 Fix closure** | Stock adjustment, reorder suggestion (quantity = expected demand × lead time, lead time is a stated assumption), recovery tracking | On `found_phantom` verdict: write an adjustment row, reset state, compute suggestion, then track sales after the fix against expected demand to produce a **measured recovery** with an interval | Manager mis-click (undo window); conflicting verdicts; no sales after fix (item may genuinely be slow) |
| **I5 Store health** | Phantom-rate estimate, trend, leak profile (share by cause), blind-spot count, weekly digest | Aggregates of I1–I4 per store per week, with uncertainty | Stores with little history; seasonal swings |

**New invariants (each tested):** a systemic item never also appears in a store list; I2/I3 never change the ranking in benchmark mode; reason codes on verdicts are enumerated and validated; measured recovery is never shown without at least the stated minimum number of confirmed fixes.

---

## 5. Architecture

### 5.0 Build phases (read this first)

| Phase | What it is | Accounts needed | Must be done by |
|---|---|---|---|
| **A: Local core** | Everything works on one laptop: engine, API, database, auth, full 3D frontend. Two commands to run. | None | Before the event, and the version we demo if the network fails |
| **B1: AWS single box** | The same Docker images on one EC2 instance with Postgres (row-level security), S3 for backups. See `docs/ARCHITECTURE.md` section 10 | AWS account | Optional, after Phase A is green |
| **B2: Free PaaS cloud** | Same code, database swapped to Supabase Postgres (adds row-level security), frontend on Vercel, API on Render | GitHub, Supabase, Vercel, Render | Optional fallback to B1 |
| **C: Stretch** | Admin 2FA, Redis rate limits, learned re-ranker, metrics dashboards, load tests | Optional | Only if time remains |

**Why phases:** an earlier draft of this spec put 12 infrastructure components in the critical path. A hackathon prototype that does not start with one command scores worse than a smaller one that does. Phase A is the product; Phase B is deployment; Phase C is polish.

### 5.1 Fixed tech stack (do not substitute)

| Concern | Choice | Notes |
|---|---|---|
| Web framework | **Next.js (App Router) + React + TypeScript strict** | Server-rendered landing text paints before 3D loads |
| 3D | **three.js through React Three Fiber + drei** (+ postprocessing on `high` tier only) | Geometry is **procedural** (boxes, lines, points), so there is no model/texture asset pipeline to break |
| Scroll and motion | **Lenis + GSAP ScrollTrigger on one GSAP-ticker clock** that also advances the canvas; camera and shader uniforms driven through refs | Real DOM scroll keeps accessibility and native feel; an idle page renders nothing |
| State and data fetching | **Zustand** (UI) + **TanStack Query** (server data) | No per-frame React state |
| Styling / UI | **Tailwind CSS + design tokens + Radix primitives** | |
| Charts / lists | **Apache ECharts** (canvas) and **TanStack Virtual** | Dense time series and 800 rows on a phone |
| API | **Python 3.12+ and FastAPI + Pydantic v2 + Uvicorn** | One language for engine and API |
| Engine numerics | **NumPy + pandas** (the existing tested approach); **DuckDB** to read and query large CSV/Parquet | No second dataframe library |
| App database | **Phase A: SQLite file. Phase B: Supabase Postgres.** Same SQLAlchemy 2 models and Alembic migrations for both | Behind a repository interface, so the swap changes configuration and one adapter, not business code |
| Large raw data | **Parquet files on disk**, queried through DuckDB. **Never loaded into the app database** | ~11M rows per table does not fit a 500 MB free database |
| Auth | **Own implementation: Argon2id + opaque server-side sessions** in an HttpOnly cookie | Not JWT. Sessions are revocable and have no token-parsing attack surface |
| Browser storage | **IndexedDB/localStorage only for:** UI preferences, the offline verdict queue, and the optional offline demo snapshot | **Never** for the dataset, credentials, or any authorisation decision |
| Same-origin API | Next.js **rewrites** proxy `/api/*` to FastAPI | Browser sees one origin, so `SameSite` cookies work (see §6) |
| Jobs | **CLI commands + a FastAPI background task** for "run now"; Phase B schedule via GitHub Actions cron or host cron | No queue server |
| Quality tooling | ruff, mypy strict, pytest, hypothesis, import-linter, ESLint, Prettier, Vitest, Playwright with axe-core checks, actionlint | |
| Security tooling | gitleaks (pinned binary), pip-audit, pnpm audit (CI) | CodeQL via GitHub if available |
| Packaging | `make dev` (two processes) **and Docker Compose** (Prompt 14B) | Docker is how an evaluator or AWS runs the same images; it is not required for local development |
| Hosting (Phase B) | **B1: AWS single EC2 box running Docker Compose with Postgres**, or **B2: Vercel (web) + Render (API) + Supabase (Postgres)** | Decision and trade-offs in `docs/ARCHITECTURE.md` section 10; free-tier facts below |

Versions are pinned to the latest stable release at scaffold time, recorded in an ADR, and locked (`uv.lock`, `pnpm-lock.yaml`). Floating versions are not allowed. GitHub Actions are pinned to full commit SHAs (`docs/CI.md`).

**Removed from the earlier draft and why:** Redis, MinIO, arq, Caddy, OpenTelemetry/Prometheus/Grafana, Trivy, k6, TOTP, LightGBM. Each added setup time and failure modes for little expected benefit before the event. They are listed as Phase C.

**Why Supabase and not Firebase:** the data is relational and time-series, and the isolation design (row-level security) is a Postgres feature. Firestore is a document database with a different rules language, so the data layer would have to be redesigned. Firebase free-tier limits were not checked.

### 5.1.1 Free-tier facts

*Checked on 2026-12-16 against the vendors' own pages. They change, so re-check before relying on them.*

| Service | What the page said |
|---|---|
| Supabase Free | 500 MB database per project; 2 active projects; projects **paused after 1 week of inactivity**; 1 GB file storage; **automatic backups not included** |
| Render Free web service | **Spins down after 15 minutes without traffic; cold start about one minute**; 750 free instance hours per month; **free Postgres expires after 30 days** (so we do **not** use Render Postgres). The page did not state RAM; do not assume a number |
| Vercel Hobby | Free; no per-project limits that matter at this scale were seen. Rewrite-specific limits were **not** checked |

**Consequences built into the design:**
1. The full engine run (all stores, 18 months) is done on a laptop or CI and produces **precomputed outputs**: candidate lists, evidence, and chart series for candidate SKUs. Only those, plus app state, go to the cloud database. A **size budget (< 300 MB, measured)** is an acceptance test.
2. The engine processes **one store at a time**; the one cross-store signal (chain-wide trend) is computed in a first pass. This keeps memory small enough for free hosting (measure, do not assume).
3. Render's free disk is not durable: nothing needed after restart lives on it.
4. Wake the Render service two minutes before any live demo. Keep Phase A running locally as the fallback.
5. Take our own database backups (documented export), because Supabase free does not.

### 5.2 System diagram

```mermaid
flowchart TB
    subgraph Browser
        W[Next.js web app<br/>R3F, Lenis, GSAP]
        L[(IndexedDB<br/>prefs, verdict queue,<br/>demo snapshot only)]
    end
    subgraph Web host
        N[Next.js server<br/>rewrites /api to API]
    end
    subgraph API host
        A[FastAPI<br/>routers, services, repositories]
        E[Engine<br/>pure functions]
        J[CLI jobs:<br/>ingest, detect, backtest]
    end
    subgraph Data
        D[(App DB<br/>A: SQLite / B: Supabase Postgres)]
        F[(Parquet files<br/>raw history, local only)]
    end
    W --> N --> A
    W -.-> L
    A --> D
    A --> E
    J --> E
    J --> F
    J --> D
```

### 5.3 Backend layering (arrows point inward only)

```mermaid
flowchart LR
    R[routers<br/>HTTP only] --> S[services<br/>use-cases, transactions]
    S --> D[domain<br/>entities, rules]
    S --> Rp[repositories<br/>storage interface]
    S --> E[engine<br/>pure math]
    Rp --> D
```

- `routers` never touch the database. `repositories` never import FastAPI. `engine` imports nothing from the rest of the app. Enforced by import-linter.
- Every store-scoped query goes through a repository method that **requires a `Scope` object** (the caller's allowed store ids). There is no method to query store data without one. This is the Phase A isolation barrier; Phase B adds Postgres row-level security underneath it.
- Response schemas are allow-lists; database models are never returned.

### 5.4 Repository layout

```
phantom-radar/
├─ README.md  RULES.md  PROMPT.md  .env.example  Makefile
├─ docs/  ARCHITECTURE ENGINE SECURITY THREAT_MODEL API DATA_CONTRACT SCORER IMPACT EVIDENCE RUNBOOK EXTENDING CI SETUP
│         DEPLOY_AWS QA problem_statement openapi.json adr/ plans/ security/audit-exceptions.md
├─ server/
│  ├─ app/        routers, services, repositories, domain, security, settings
│  ├─ engine/     contract, demand, filter, features, typology, optimise, impact, (stretch: rerank, calibrate)
│  ├─ cli/        ingest, detect, backtest, create-admin, export-snapshot
│  ├─ migrations/
│  └─ tests/      unit, property, integration, security, causality
├─ web/
│  ├─ app/        routes
│  ├─ components/
│  ├─ three/      scenes, materials, shaders, camera paths, quality tiers
│  ├─ lib/        api client, motion, tokens, offline queue
│  └─ tests/      unit, e2e, visual
├─ scripts/       check_ci.py, contrast_check.ts, smoke_test.py (and the AWS backup/restore scripts if Phase B1 is built)
├─ data/          raw/ (git-ignored), parquet/ (git-ignored), samples/ (synthetic only)
├─ reports/       generated, stamped with commit and dataset hash
└─ .github/       workflows/ci.yml (from docs/CI.md), dependabot.yml
```

### 5.5 Extensibility (for the surprise on-site challenge)

| Registry | Add a… | Example surprise |
|---|---|---|
| **Ingest adapters** | file/API format or column mapping | A new data file or feed |
| **Detectors / features** | evidence signal or detector | A new anomaly type |
| **Objectives** | ranking objective | "Prioritise perishables" |
| **Views** | dashboard panel or 3D layer | New report or role |

Configuration (hazard, budget, objective, thresholds) is a versioned config row, changeable without redeploy and written to the audit log.

---

## 6. Security design

Security is designed from a threat model, then verified by tests. **Nothing is called "secure" in the repo unless the matching test or scan output exists.** Items are labelled by the phase in which they exist.

### 6.1 Threat model summary (STRIDE)

| Threat | Example | Control |
|---|---|---|
| Spoofing | Guessed or stolen password; stolen session | Argon2id; lockout and per-IP/account rate limit; random 256-bit session ids, stored only as hashes; HttpOnly + Secure + SameSite cookie; idle and absolute timeouts; rotate id on login; revoke on logout |
| Tampering | Manager edits another store's verdict | Scoped repositories (A) + RLS (B); verdicts append-only; strict input schemas |
| Repudiation | "I never changed that" | Append-only hash-chained audit log |
| Information disclosure | IDOR, over-broad responses, secrets in logs | Allow-list response schemas; no secrets or PII in logs; generic errors; secrets only in environment |
| Denial of service | Login flood, huge upload | Rate limits (in-process, **single instance only: stated limitation**), size caps, parse timeouts |
| Elevation | Role escalation, mass assignment | Role and store ids come only from server records; `extra="forbid"` on every request model; deny-by-default policy |

### 6.2 Controls

**Phase A**
- Argon2id; breached/common-password rejection; lockout with back-off; generic login errors.
- Opaque server-side sessions as above. **No open sign-up**: first admin created by CLI; everyone else joins by single-use invite code (bound to role and store, expiring, stored hashed) or an access request that an admin must approve. Password reset is admin-issued in Phase A. Demo accounts exist only in demo mode with random passwords shown once. Invite and sign-up endpoints are rate limited and return uniform responses where possible.
- CSRF: `SameSite=Lax` cookie **plus** required custom header and `Origin` check on all state-changing requests.
- Deny-by-default policy module (route → role + store scope). Scoped repositories as in §5.3.
- Security headers on API and web: CSP (no `unsafe-inline` for scripts; nonce where needed), `X-Content-Type-Options`, `Referrer-Policy`, `Permissions-Policy`, frame-ancestors none, HSTS when served over HTTPS. CORS allow-list of exact origins (normally unnecessary because of the same-origin proxy).
- Strict Pydantic models, enum fields, length limits, parameterised queries only.
- Uploads: size cap, content sniffing, row/column caps, parse timeout in a separate process, quarantine, immutable raw copy with SHA-256. CSV exports neutralise cells starting `= + - @`.
- Hash-chained audit log with a verify command.
- gitleaks pre-commit and CI; pip-audit and npm audit in CI; lockfiles.

**Phase B additions**
- Postgres row-level security on every store-scoped table; the API connects as a **non-owner role** that cannot bypass it; the per-request store list is set for the transaction only. A test proves the database blocks cross-store reads even when the application-level check is removed.
- Supabase **service-role key is never used and never placed in the frontend or repo**; the API uses a database connection string only.
- Secrets live in host environment variables (Render, Vercel), never in git.

**Phase C**
- Admin TOTP, Redis shared rate limits, metrics and alerting, container scanning, load tests.

### 6.3 What we will not claim

Not "unhackable", "military-grade" or "OWASP compliant". We will say which OWASP ASVS Level 1 items were checked, with pass / fail / not applicable and the evidence, in `docs/SECURITY.md`. Until Phase B is done, the README says store isolation is enforced **in the application layer**, not in the database.

---

### 6.4 Self-challenge review

*Where this plan can fail at national level, and how it is handled.*

| # | Weakness | How the plan handles it |
|---|---|---|
| 1 | The core idea (hidden-state filter on sales) is a known technique, so it will not win on novelty | Win on execution: causality proof, closed feedback loop, honest evaluation, security, runnable product, first impression |
| 2 | Scope too big for the time | Phases A/B/C; non-negotiables listed in `PROMPT.md` Appendix A |
| 3 | Calibration needs labels. The hidden labels are for scoring, and may not be given to us | Scores are shown as a **suspicion score**. They are called probabilities only where a labelled sample or verified verdicts let us measure calibration. Training on the hidden evaluation labels, if they leak to us, would be cheating and is forbidden |
| 4 | A learned re-ranker needs labels we may not have | Moved to Phase C and gated |
| 5 | Free tiers are small and sleep | Precomputed outputs, size budget, wake-up step, local fallback |
| 6 | Cross-site cookies break between Vercel and Render | Same-origin rewrites proxy |
| 7 | `misplaced`/`delisted` typing cannot be validated without location or range data | Rule-based and labelled as hypotheses in the UI; never reported as a measured accuracy |
| 8 | Business-value mode needs price/margin data that may not exist | Mode is enabled only if those columns exist; otherwise hidden |
| 9 | Heavy 3D may fail on the evaluator's machine or in headless tests | `static` tier is a complete, fully functional 2D product; every feature works without WebGL |
| 10 | The AI evaluator may run the repo from a clean clone | README run steps are tested from a clean clone (Prompt 31); synthetic sample data ships in the repo |
| 11 | Antigravity may produce plausible but wrong code or invent library APIs | One prompt per layer, pinned versions, mandatory gates with real output, independent audit prompt |
| 12 | Raw `localStorage` as a database is insecure (readable by any script on the page, ~5 MB limit, per-browser) | Browser storage is restricted to the three uses in §5.1 |
| 13 | CI is red when it matters, or an agent declares it green without proof | `docs/CI.md`: aggregate `ci-green` check, every gate is a `make` target, pinned and linted workflow, `scripts/check_ci.py`, and a human verification step after every push (the agent reports `CI on GitHub: unverified`) |
| 14 | The 3D looks generic, or runs badly on the evaluator's machine or a phone | §7.9 quality bar (Q1–Q12) and per-tier budgets, a specimen page to judge materials, one-clock render loop, automatic tier downgrade, complete `static` tier |

---

## 7. Frontend design: "The Shadow Shelf"

### 7.1 Concept

**The idea in one line:** the system still sees a product's *shadow* (the stock record) after the product itself is gone.

In the 3D world, real stock is a **solid, matte, colourful clay-toy box** in soft daylight. A phantom is a box whose object has vanished but whose **soft shadow and a dotted outline remain**. The whole product speaks this language: solid colour = confirmed stock, outline-and-shadow = suspicion. It is bright, warm and tactile, like a sunlit shop, not a dark neon dashboard.

The twelve reference sites are used for **technique only** (scroll choreography, camera moves, instancing, transitions). Many of them are dark and cinematic; our look is deliberately different. Before implementation the team opens each, notes the signature interaction in `docs/adr/0001-motion-references.md`, and records what is borrowed as a technique and what is original. On 2026-12-17 only lusion.co and unseen.co were re-confirmed to exist (by web search); the other ten were not re-opened, so Prompt 17 opens every one in a real browser first and replaces any dead link. Copy no assets, layouts, code or branding.

### 7.2 Anti-"AI slop" rules

*Binding. The final audit prompt checks them.*

- **No purple, violet or indigo-to-magenta hues anywhere. No gradient blobs, no gradient text, no gradient buttons.** Colour comes from flat fields and tonal steps of one hue.
- **No dark-mode-by-default, no neon glow, no glassmorphism/frosted cards, no floating orbs.** The base is light.
- **No generic SaaS look:** no identical rounded-card grids, no centred hero with a gradient headline, no emoji as icons, no stock illustrations, no lorem ipsum, no "Welcome back 👋".
- **No default font stacks.** Use the type system in §7.4.
- **Copy is specific:** real numbers from the data, real SKU examples, plain verbs. No "revolutionise", "seamless", "powerful", "cutting-edge".
- **Every screen has one clear job and one primary action.** Dense data screens are calm and tidy; expressive moments are reserved for the landing and transitions.
- **Retail-native visual vocabulary:** shelf-edge price tags as list rows, barcode-stripe dividers, stamped type labels, sticker badges, crate/box forms, tape strips. Used with restraint.
- **Motion has meaning:** things move to show cause and effect (a box dissolving to its shadow, a card flying into a ranked stack), never for decoration alone.
- A screenshot test captures every screen; the reviewer prompt must name anything that looks templated.

### 7.3 Colour system

Bright, varied, warm. Seven hues plus neutrals; **starting values**, which the agent must check for contrast and may nudge, recording the final values in `docs/adr/0003-fonts-colour.md`.

| Role | Name | Starting value | Use |
|---|---|---|---|
| Page | Paper | `#FFF7E8` | Main background |
| Surface | White | `#FFFFFF` | Cards, inputs |
| Text | Ink | `#1B2335` | All body and headings |
| Suspicion / urgent | Tomato | `#FF5A44` | Phantom, alerts, primary action |
| Attention / in progress | Sunflower | `#FFC21F` | Highlights, pending (text on it is Ink, not white) |
| Verified / healthy | Grass | `#25B26B` | Confirmed stock, success |
| System / information | Sky | `#2F9CFF` | Links, system-stock figures, charts |
| Secondary | Teal | `#12B5AB` | Secondary charts, systemic issues |
| Warm accent | Orange | `#FF8A2B` | Reorder, time-sensitive |
| Soft accent | Rose | `#FF86A5` | Illustrative accents only |

Rules: text contrast ≥ 4.5:1 and large text/UI ≥ 3:1, **computed by a script in CI**, not eyeballed; colour is never the only carrier of meaning (also use shape, label or pattern); landing sections change background through **flat colour wipes** (paper → sunflower → sky → mint → tomato tint → paper) driven by scroll; no full-screen dark sections; charts use at most four hues and a colour-blind-safe check is recorded.

### 7.4 Typography and iconography

- Display: **Bricolage Grotesque**. Text: **DM Sans**. Numbers and tags: **JetBrains Mono**. All are open-licence Google Fonts (the agent verifies each licence and records it), self-hosted with `next/font`, with size-adjusted fallbacks to avoid layout shift.
- Big, confident headlines with tight tracking; numbers set in mono with tabular figures.
- One open-licence icon set (agent verifies licence), drawn at one stroke weight, with two-tone fills from the palette. No emoji.

### 7.5 Scroll story (public landing)

| Act | Scroll beat | 3D / motion | Message |
|---|---|---|---|
| 0 | Preloader | Colourful boxes drop onto a shelf one by one; the real loading progress fills a price-tag | Brand reveal |
| 1 | "The screen says 6." | Camera glides to one slot on a sunlit shelf; a shelf-tag counter shows 6 | What the system believes |
| 2 | "The shelf says 0." | The box lifts away and fades; only its soft shadow and dotted outline stay | The phantom |
| 3 | "Nobody noticed for 26 days." | Two ribbons scrub through time: stock steady, sales flatline | Why it hides |
| 4 | "We measure how strange the silence is." | A draggable "days silent" slider; the outline and shadow darken as odds rise; slow movers need longer, fast movers shorter | The model, made tangible |
| 5 | "Is it your shelf, or the chain's?" | Many stores light up at once and fly to an HQ tray | Systemic routing |
| 6 | "20 slots. The best 20." | Hundreds of tags fly into a ranked stack | The budget |
| 7 | "Fix it, then prove it." | A confirmed box returns to the shelf; sales ribbon resumes; rupee counter ticks with the arithmetic | Closure and impact |
| 8 | Call to action | Camera moves through the shelf into the Login page | Enter |

Background colour wipes between acts (§7.3). Copy is short and uses the real RT-01 example.

### 7.5.1 Act sheet

*[Target] values: the build measures and may adjust them, recording changes in `docs/adr/0001-motion-references.md`. Instances are listed as high / medium / low tier. Every act has one message, one hero object and one driver.*

| Act | Scroll length | Camera | Hero objects and instances | Driver | DOM anchor (readable without 3D) |
|---|---|---|---|---|---|
| 0 Preloader | pinned until loaded | fixed three-quarter view | 24 / 24 / 12 boxes drop onto a shelf | real loading progress fills a price tag | a `<progress>` element and the product name |
| 1 "The screen says 6." | 120 vh | dolly-in along a short curve to one slot, FOV about 35° | shelf wall plus one hero box; shelf-tag counter | scroll progress | the heading and the number 6 |
| 2 "The shelf says 0." | 120 vh | near-static, orbit at most 12° | hero box lifts and dissolves; its shadow decal and dotted outline stay | `uPhantom` 0 → 1 | heading and a one-line description |
| 3 "Nobody noticed for 26 days." | 150 vh | side pull-back | two ribbons of 26 bars each (stock steady, sales flat): 52 / 52 / 52 | scrubbed day index 0 → 26 | a day counter in text |
| 4 "How strange is the silence?" | 150 vh, pinned | static | three comparison boxes (slow, medium, fast seller) | draggable days-silent slider | the slider with `aria-valuetext`; labelled *illustration, synthetic parameters* |
| 5 "Your shelf, or the chain's?" | 150 vh | rise to a wide view of a 5 × 5 store grid | 25 store tiles with mini shelves: 600 / 300 / 150 boxes; flagged tiles fly to an HQ tray | progress | "9 of 25 stores" as text (synthetic) |
| 6 "20 slots. The best 20." | 150 vh | tracks the flow into a stack | tags: 480 / 240 / 96, ending in a ranked stack of 20 | progress | the heading and the number 20 |
| 7 "Fix it, then prove it." | 150 vh | settles back on the first shelf | box returns, sales ribbon resumes, rupee counter | progress plus the arithmetic | the arithmetic as text, labelled synthetic |
| 8 Call to action | 100 vh | passes through the shelf gap into Login | the shelf frame only | progress; route change at the end | a real link to `/login` |

Total scroll is about 1,100 vh. No act is longer than 2.5 viewport heights.

### 7.6 Pages and in-app 3D

- **Login / Sign-up:** a split layout with a live miniature shelf scene (cheap, instanced) on one side (Prompt 15B builds the page with a designed static panel; Prompt 17B mounts the live scene into it); form on the other; invite code field with clear error states; access-request fallback; accessible labels; no placeholder-only inputs; password manager friendly.
- A persistent canvas behind routes keeps transitions continuous. The **store twin** is one instanced mesh: solid colour for confirmed stock, outline and shadow for suspicion; hover or tap selects a SKU, which opens the detail drawer.
- Every fact shown only in 3D also exists as DOM text.

### 7.7 References (technique study)

| Reference | Technique to study | Used for | Acceptance test: what must be true in our build |
|---|---|---|---|
| palmo.co.in | Scroll-led narrative with a hero object transforming through sections | Landing act structure | One hero box persists across at least six acts and visibly changes state (stock → phantom → fixed) |
| lusion.co | Physics-feeling motion, soft lighting, playful hover reactions | Micro-interactions, product-box hover | Every hero object shows a visible hover or tap response and returns to rest; no dead hover |
| unseen.co | Cinematic camera moves, big typographic scale, page transitions | Camera dolly through the shelf, route transitions | The move into Login leaves no empty-canvas flash; the same WebGL context survives the route change |
| petralithe.com | Material and shader showcase, mineral-like surfaces | Clay material and outline-and-shadow shader | The specimen page shows both at three tiers; both appear in the shader inventory |
| cornrevolution.resn.global | Instanced objects en masse, scroll-triggered transformations | Hundreds of instanced products on the shelf wall | At least 480 instances transform in one scroll beat with one draw call per instanced mesh (`renderer.info` recorded) |
| xr.noomoagency.com | Immersive UI, depth, HUD overlays | In-app HUD over the 3D twin | HUD values are DOM text, readable by a screen reader |
| vision.avatr.com | Product-reveal lighting and slow orbit | Hero reveal | Orbit at most 12°, eased light, no spin; reduced motion shows a still pose |
| porsche.com/motorsport | Data-meets-speed storytelling, strong grid and type | Data typography and number counters | Numbers use tabular mono figures; a counter animates only when its value really changes |
| lunarwheel.it | Scroll-scrubbed timeline of a single object | Sales-vs-stock ribbon scrub | Scrolling back restores the earlier day exactly (automated pose test) |
| awwwards three.js / animation lists | Pattern catalogue | Review for performance tricks and pitfalls | The ADR lists at least three pitfalls found and how the build avoids each |
| teasertrack.cc, scrollytelling.ai | Scroll-story catalogues | Pacing and section length | No act exceeds 2.5 viewport heights; each act carries one message |

### 7.8 Performance and accessibility rules

*[Target]: each number is measured before it is claimed.*

- **One** canvas, **instanced** geometry, no per-frame React state, uniforms updated by refs, frame loop on demand when idle.
- Asset budget: Procedural geometry (no model or texture downloads), lazy-loaded 3D chunk, non-3D landing text usable before the canvas boots.
- **Quality tiers:** `high` (desktop GPU), `medium` (laptop/tablet), `low` (phones: lower DPR cap, fewer instances, no post-processing), `static` (no WebGL or reduced motion: a fully designed 2D page with CSS colour wipes and still imagery, **and every product feature works**). Tier chosen from GPU hints plus a live frame-time monitor that downgrades automatically.
- `prefers-reduced-motion` honoured; every animation has a still equivalent; keyboard navigable; focus order logical; contrast checked; all information in 3D is repeated in DOM text for screen readers.
- Pause rendering when the tab is hidden; dispose geometries and textures on route change; no layout thrash.
- **Targets to verify, not promises:** LCP < 2.5 s on throttled mobile for the landing text; CLS < 0.1; sustained ~60 fps on a mid-range phone in `medium`, ≥ 30 fps floor in `low`. Test in headless Chromium with software GL gives *pessimistic* numbers; final figures must come from a real phone and be recorded with the device model.

### 7.9 3D quality bar and budgets

Every 3D prompt (15B, 16, 16B, 17, 17B, 18) answers Q1–Q12 in its report with evidence (a screenshot path, a number or a test name). A "no" is fixed or listed as a known miss. Numbers below are **[Target]**; measured values go to `docs/EVIDENCE.md` with the device and browser.

| # | Quality item | How it is checked |
|---|---|---|
| Q1 | **Silhouette.** Each hero object (box, shelf, tag, crate) reads as a recognisable flat silhouette at 160 px wide | Contact-sheet screenshot on the specimen page |
| Q2 | **One light story.** A single key-light direction in every scene; shadows soft and on the same side | Contact-sheet comparison |
| Q3 | **Tokens only.** No colour literal in `web/three/` | Automated test fails the build |
| Q4 | **Matte clay.** Roughness inside a recorded band, no emissive, no specular glare, no bloom or glow | Material parameter test and screenshot |
| Q5 | **Clean edges.** Bevelled boxes; no shimmer in a slow camera move | 2-second capture and review; anti-aliasing mode recorded per tier |
| Q6 | **Motion has a cause.** Each moving thing has a one-line reason in the act sheet; durations and easings come from motion tokens; scrub is reversible | Act sheet review; automated pose test |
| Q7 | **Camera is continuous.** No pops in a scripted scroll; field of view 28–45°; no roll except Act 8 | Scripted scroll records the largest per-frame position jump |
| Q8 | **Budgets met** (table below) | `renderer.info` and frame-time capture, saved under `reports/perf/` |
| Q9 | **Fallbacks.** `static` tier complete; reduced-motion poses; context loss handled | Playwright with forced tier and `WEBGL_lose_context` |
| Q10 | **Accessible.** Canvas is `aria-hidden`; every 3D fact also exists as DOM text; keyboard path | Automated test plus axe-core |
| Q11 | **Not templated.** Written critique against §7.2 using the screenshots | Critique file in `reports/3d/` |
| Q12 | **Clean lifecycle.** After 10 route changes the geometry and texture counts in `renderer.info.memory` return to baseline; zero console errors or warnings | Playwright script |

Budgets by tier **[Target]**:

| | `high` | `medium` | `low` | `static` |
|---|---|---|---|---|
| Pixel-ratio cap | 2 | 1.5 | 1 | n/a |
| Landing instances, peak act | 600 | 300 | 150 | 0 |
| Store twin instances | 800 | 800 | 400, top-ranked first | 0 (accessible list only) |
| Draw calls, landing peak | ≤ 60 | ≤ 45 | ≤ 30 | 0 |
| Triangles, landing peak | ≤ 400 k | ≤ 200 k | ≤ 80 k | 0 |
| Shadows | one soft shadow map for the hero, plus contact shadows | contact shadows only | pre-drawn blob shadows | none |
| Post-processing | subtle ambient occlusion and SMAA only | none | none | none |
| Frame-time goal | p95 ≤ 16.7 ms on a desktop GPU | p95 ≤ 16.7 ms on a mid-range laptop or phone | p95 ≤ 33 ms | n/a |

Motion tokens (defined once in `web/lib/tokens.ts`, **[Target]** ranges): micro feedback 120–180 ms, interface transitions 200–300 ms, scene beats 600–900 ms; ease-out for arrivals, ease-in-out for camera, linear only for scroll-scrubbed values.

---

## 8. Data flow and daily operation

```mermaid
sequenceDiagram
    participant S as Store systems
    participant I as Ingest worker
    participant E as Engine
    participant DB as Postgres
    participant M as Manager phone
    S->>I: Yesterday's sales + stock (file or API)
    I->>DB: Validate, quarantine bad rows, upsert idempotently
    I->>E: Update saved filter state with the new day
    E->>DB: Candidate scores + evidence + type
    DB-->>M: 06:00 daily list (max 20)
    M->>DB: Verdict per SKU (found / fine / misplaced / delisted / skipped)
    DB->>E: Reset state, correct stock, feed calibration
```

Real-time stance: the data is daily, so the honest design is a **scheduled incremental job per store time zone**, plus an on-demand "recompute now" button for admins. We do not pretend to be streaming.

---

## 9. Quality gates (what an automated code evaluator will look for)

| Gate | Enforced by |
|---|---|
| Typed, linted, formatted | `mypy --strict`, `ruff`, ESLint strict, Prettier in CI |
| Tests | Unit + property (hypothesis) + integration + security + causality + Playwright; coverage threshold on `engine/` |
| Clear architecture | Layer import rules enforced by import-linter |
| Reproducible | `make setup`, `make dev`, `make test`, `make backtest` work from a clean clone (verified in Prompt 31) |
| Dataset utilisation | Every provided file is used and `docs/DATA_CONTRACT.md` says how |
| Honest docs | `docs/EVIDENCE.md` lists each claim, the command, the date, the data |
| Documentation | Architecture, engine, API (OpenAPI), security, runbook, extending guide, CI, ADRs |
| Continuous integration | `ci-green` required check; pinned, linted workflow; `make ci-full` reproduces it locally (`docs/CI.md`) |

### 9.1 Continuous integration

GitHub Actions runs `server`, `web`, `e2e`, `audit` and `secrets` jobs, and an aggregate job `ci-green` that fails if any required job failed, was cancelled or was skipped. Each job only calls `make` targets. After every push the human waits for `ci-green`; an agent can never declare CI green because it cannot push. The full contract, the reference workflow (linted with actionlint on 2026-12-17, **not yet run on GitHub**), the failure catalogue and the verification steps are in [`docs/CI.md`](docs/CI.md).

---

## 10. Setup and run

Full environment and account steps, including every value you must create and where it goes, are in `docs/SETUP.md` (created by Prompt 0) and in the manual-work checklist at the top of [`PROMPT.md`](PROMPT.md).

```
make setup            # installs server and web dependencies (checks tool versions first)
make seed-synthetic   # builds clearly labelled synthetic data and the app database
make dev              # API on :8000, web on :3000 (two processes)
make submit           # writes the ranked list in the organisers' exact format (from the walking skeleton onward)
make test             # unit, property, integration and security suites
make e2e              # Playwright end-to-end tests (needs a browser)
make ci               # lint, types, tests, audits (fast)
make ci-full          # ci plus e2e: what GitHub runs, on your laptop
make backtest         # writes reports/ stamped with commit and dataset hash
make seed-real        # after placing official files in data/raw/
```

*(These targets are the intended interface; the build prompts create them. Until Prompt 31 passes, treat them as unverified.)*

---

## 11. Plan for the 36-hour event

| Phase | Goal |
|---|---|
| **Before the event** | PROMPT.md Layers 0–5 on synthetic data, then Layer 6 hardening; Layer 7 (cloud) only if Phase A is green |
| **Hour 0–3** | Real data intake and profiling, fix the contract, first real backtest numbers |
| **Hour 3–10** | Absorb the surprise challenge through a registry module; keep `main` runnable |
| **Hour 10–24** | Model tuning only through the backtest harness; polish 3D and mobile |
| **Hour 24–32** | Security and test pass; performance pass on a real phone; README and EVIDENCE update |
| **Hour 32–36** | Freeze, rehearse the demo and Q&A, local fallback ready, recorded video backup |

### Jury Q&A topics
Why a hidden-state model and not a classifier · how leakage is prevented (show the perturbation test) · what the score means and when it is a probability · what happens to slow movers · how the 20-cap trades precision against recall · how verdicts improve the system · how a manager is blocked from other stores (show the test) · what was synthetic vs real · what we did not finish.

---

## 12. Honesty and AI-use declaration

The code, documentation and this specification were produced with AI assistance (Claude for specification, prompts and review, Gemini Antigravity for implementation). The team declares this as the organisers require, reads and understands every module, and verifies behaviour through the tests listed above. Metrics are reported only from commands in `docs/EVIDENCE.md`. Confirm with the organisers that AI-written code is permitted for the prototype stage.

## 13. Team

Trailblazers, MLRIT Hyderabad. *Names and roles: fill in.*

## 14. Licence

Choose before publishing (MIT suggested).

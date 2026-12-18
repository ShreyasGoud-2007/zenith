# Phantom Radar: Architecture

> **Status.** Design document. Boxes and flows describe what the build prompts create. Anything marked **[Target]** is a commitment, not a claim that it exists. Sizes, speeds and costs are budgets to be measured, never results. Facts about AWS and other vendors were checked on 2026-12-13 to 2026-12-17 against their own pages and can change.

## 1. One-paragraph summary

Phantom Radar is a three-part system: a **detection engine** (pure Python maths that finds SKUs whose stock record is probably wrong), a **secure server** (FastAPI that applies who-can-see-what rules, stores verdicts and serves results), and a **3D web app** (Next.js that turns results into a daily list a store manager can clear on a phone). Everything is packaged in **Docker** so it runs the same on a laptop, on an evaluator's machine and on AWS.

## 2. System context

```mermaid
flowchart LR
    M[Store manager<br/>phone] --> W
    A[Regional analyst<br/>and HQ planner] --> W
    AD[Admin] --> W
    subgraph Phantom Radar
        W[Web app]
        S[Server API]
        E[Detection engine]
        D[(Data stores)]
    end
    W --> S --> D
    S --> E
    F[Official RT-01 files<br/>sales, stock, promo, stores] -->|ingest| S
    SC[Organisers' evaluate.py] -.->|scores submission file| S
```

**External inputs:** the RT-01 data files, the organisers' scorer, and (on the day) a surprise requirement. There are no third-party APIs in the core product.

## 3. Containers (what runs)

```mermaid
flowchart TB
    subgraph Browser
        UI[Next.js pages + R3F canvas]
        IDB[(IndexedDB<br/>prefs, offline queue)]
    end
    subgraph Web container
        N[Next.js server<br/>rewrites /api]
    end
    subgraph API container
        R[Routers] --> SV[Services] --> RP[Repositories]
        SV --> EN[Engine package]
    end
    subgraph Jobs
        CLI[CLI: ingest, detect, backtest,<br/>export-snapshot, train]
    end
    subgraph Storage
        DB[(App DB<br/>SQLite or Postgres)]
        PQ[(Parquet history)]
        MD[(Model + report files)]
    end
    UI --> N --> R
    UI -.-> IDB
    RP --> DB
    CLI --> EN
    CLI --> PQ
    CLI --> DB
    CLI --> MD
    EN --> MD
```

| Container | Responsibility | Never does |
|---|---|---|
| **web** (Next.js) | Pages, 3D scene, forwards `/api` to the API so the browser sees one origin | Holds secrets, makes access decisions |
| **api** (FastAPI) | Auth, sessions, policy, scoped reads/writes, verdicts, exports | Heavy computation (reads precomputed results) |
| **engine** (Python package) | Demand, suspicion, evidence, typology, routing, optimiser, impact | Network, database, clock |
| **jobs** (CLI) | Ingest, nightly detect, backtest, snapshot export, optional model training | Serve web traffic |
| **app DB** | Users, invites, candidates, verdicts, audit chain, config | Store the raw 11M-row history |
| **Parquet files** | Canonical history, read with DuckDB | Hold users or state |

## 4. Data architecture

```mermaid
flowchart LR
    RAW[Raw files<br/>immutable, SHA-256 named] --> V{Validate}
    V -->|bad rows| Q[(Quarantine<br/>+ reason)]
    V -->|good rows| PQ[(Canonical Parquet)]
    PQ --> ENG[Engine run<br/>one store at a time]
    ENG --> CAND[(Candidates, evidence,<br/>chart series)]
    CAND --> DB[(App DB)]
    DB --> API[API]
    API -->|verdicts| DB
    DB -->|labels, state resets| ENG
```

| Layer | Content | Store | Mutable? |
|---|---|---|---|
| Raw | Files as received | `data/raw` and hashed copies | No |
| Canonical | Cleaned history; **no record stays distinct from zero** | Parquet | Re-built, never hand-edited |
| Derived | Candidates, evidence, onset, cause hypotheses, systemic issues, detectability, chart series | App DB | Re-built each run |
| State | Saved filter state per SKU-store | App DB | Updated daily |
| Human input | Verdicts (append-only), stock adjustments, invites, audit chain | App DB | Append-only where it matters |

**Why two stores:** raw history is about 11 million rows per table, so it stays in files. Only precomputed outputs and app state go in the database. That keeps a free-tier or small database small (**[Target]** under 300 MB, measured).

## 5. Detection engine

```mermaid
flowchart LR
    A[L1 Contract and quality gates] --> B[L2 Expected demand]
    B --> C[L3 Suspicion filter]
    C --> D[L4 Evidence features]
    D --> E[L7 Typology]
    E --> F[I1 Systemic router]
    F --> G[I2 Onset and cause]
    G --> H[I3 Detectability]
    H --> I[L8 Budget optimiser<br/>max 20 per store per day]
    I --> J[Daily list + reasons]
    J --> K[Verdicts]
    K --> L[I4 Fix closure<br/>stock fix, reorder, recovery]
    L -->|reset + labels| C
    M[[Optional ML: learned demand,<br/>re-ranker; gated]] -.-> B
    M -.-> I
```

Rules of the engine, each backed by a test:
1. **Causal:** the list for day *t* uses only data before *t* (perturbation test).
2. **Pure:** no I/O, no clock, explicit seeds, one config object.
3. **At most 20** per store per day, empty slots allowed.
4. **Incremental = replay:** one new day updates saved state to the same answer as a full recomputation.
5. **Stock-out days are not phantom evidence; missing rows are not zero.**
6. Features whose inputs are missing switch off and say so.

## 6. Two key flows

**Morning list**

```mermaid
sequenceDiagram
    participant P as Phone
    participant W as Web
    participant A as API
    participant R as Repository
    P->>W: open Today's 20
    W->>A: GET daily-list (cookie)
    A->>A: session, CSRF, policy, build Scope
    A->>R: read candidates (Scope required)
    R-->>A: at most 20 rows
    A-->>W: allow-list JSON
    W-->>P: ranked tags + chart on tap
```

**Verify and fix**

```mermaid
sequenceDiagram
    participant P as Phone
    participant Q as Offline queue
    participant A as API
    participant E as Engine
    P->>Q: verdict + reason code + idempotency key
    Q->>A: POST verdict (retry until ok)
    A->>A: append-only write, audit entry
    alt phantom confirmed
        A->>E: closure: stock adjustment, reset state, reorder suggestion
    end
    E-->>A: new state
    Note over A,E: later: sales after the fix are compared with expected demand to measure real recovery
```

## 7. Security architecture

```mermaid
flowchart LR
    B[Browser<br/>untrusted] -->|HTTPS| E[Edge: TLS, headers]
    E --> W[Web server<br/>no secrets]
    W --> A[API<br/>trust boundary]
    A -->|Scope-only queries| R[Repositories]
    R --> DB[(DB<br/>RLS in Postgres)]
    A --> AU[(Audit chain)]
```

| Boundary | Control |
|---|---|
| Browser to API | Same-origin via rewrite; HttpOnly session cookie (random id, only its hash stored); CSRF header plus Origin check; CSP; rate limits |
| API internals | Deny-by-default policy; `Scope` built only from server records; strict input models; allow-list responses |
| API to DB | Repositories need a `Scope`; Phase B adds Postgres row-level security under a non-owner role |
| Admin | Invite-only sign-up; admin approves requests; destructive actions need a fresh login |
| Evidence | Hash-chained audit log with a verify command; security tests are the proof, not adjectives |

## 8. Frontend architecture

- One persistent canvas behind routes. Scenes are registered, updated through refs, never through per-frame React state.
- Lenis smooths scrolling and drives GSAP ScrollTrigger on a single loop; scroll progress feeds camera, uniforms and background colour wipes.
- **Quality tiers** `high / medium / low / static`, chosen from hardware hints and a live frame-time monitor that downgrades automatically. `static` is a complete 2D app.
- Server data via TanStack Query; UI state via Zustand; browser storage only for preferences, the offline verdict queue and an optional demo snapshot.

## 9. Machine learning: is it worth it, and is it feasible?

**Short answer:** the core is deliberately a statistical model, not trained ML, because we have no labelled data to train on. ML can still help in one place without labels, and in another once real verdicts exist. Everything ML is **optional, gated by the backtest, and off by default.**

| # | Idea | Needs labels? | Feasible before the event? | Expected value | Decision |
|---|---|---|---|---|---|
| M1 | **Learned demand model** (gradient-boosted model with a Poisson-type objective that predicts expected units per SKU-store-day from past sales, promo, weekday, store format, trend) | No: it learns from sales only | Yes, trains in minutes on a laptop | Better expected demand on promo, seasonal and trending SKUs, so fewer false alarms. Size of gain is unknown until measured | **Time-boxed experiment** after real data arrives. Ship only if the backtest shows an improvement on earlier windows; otherwise report "tried, no gain" |
| M2 | Supervised re-ranker on suspicion features | Yes | No: the hidden labels are for scoring, not for us. **Never train on them** | Possibly good later | Only after real manager verdicts exist (post-event). Phase C |
| M3 | Isolation Forest or other generic anomaly detector | No | Yes | Low: hard to explain, usually worse than a model that knows how sales work | Not used |
| M4 | Survival model for onset time | Yes | No | Unknown | Not used |
| M5 | LLM-written explanations (for example through Amazon Bedrock) | No | Yes, but adds cost, latency and hallucination risk | Friendlier text | **Not in the scoring path.** If used, the model may only rephrase a fixed evidence record and every number is checked against it. Safer alternative: **translated templates** (Telugu, Hindi) for managers |
| M6 | Amazon Forecast | n/a | **Not available to new customers** (AWS closed it on 2024-07-29) | n/a | Not used |
| M7 | SageMaker training or hosting | n/a | Possible, unnecessary | Adds setup and cost with no accuracy benefit at this data size | Not used; train locally, store the model file |

**How M1 would work, if built**

```mermaid
flowchart LR
    PQ[(Parquet history)] --> FE[Features from past only]
    FE --> TR[Train on rolling past window<br/>exclude suspicious stretches]
    TR --> CV[Time-based validation]
    CV --> G{Gate: beats the statistical<br/>demand model on earlier windows?}
    G -->|yes| MD[(Versioned model file<br/>+ dataset hash)]
    G -->|no| OFF[Stay with statistical model]
    MD --> ENG[Engine L2 uses it]
```

Risks to manage: training on periods that were already phantom (exclude suspicious stretches; refit only on past data), leakage (rolling origin only), runtime (train offline in the CLI, never inside the web server), explainability (feature importances plus the same evidence strings), and time (cap the experiment at a few hours; the statistical model must already work).

**Does it help beat other teams?** Only if the backtest shows a real gain. A learned component that is measured and gated is a credible "technical depth" point. A decorative model that does not improve the score is a liability in jury questions.

## 10. Deployment views

### 10.1 Decision

| Question | Answer |
|---|---|
| Docker or AWS? | **Both, in different roles.** Docker is the packaging and the guaranteed way to run it anywhere. AWS is a hosting target on top of Docker. |
| Required for the evaluator? | Docker Compose or plain `make dev`, never a cloud account |
| Why AWS at all? | The event is tied to AWS Community Day, so an AWS deployment and a scale-out story are natural talking points |
| Risk | Cost after credits end, and extra setup time. Treat AWS as optional polish after the local product is green |

### 10.2 Profiles

| Profile | Runs on | Pieces | Use it for |
|---|---|---|---|
| **A. Local** | Laptop | `make dev`, or Docker Compose with web, api and an SQLite volume | Development, evaluator, offline demo (always works) |
| **B1. AWS single box** | One EC2 instance (a free-plan-eligible type such as T3.small, per AWS's page) | Docker Compose: web, api, Postgres 16 with a volume, a reverse proxy for HTTPS; S3 bucket for backups and artefacts | A live link on AWS with real Postgres row-level security and no free-tier database limits |
| **B2. Free PaaS** | Vercel + Render + Supabase | As in the README | Fallback if AWS is not set up. Sleep and size limits apply |
| **C. AWS scale-out (design only, not built)** | CloudFront, ECS Fargate, RDS Postgres, S3, EventBridge schedule | Shown below | "How it grows" slide |

```mermaid
flowchart LR
    U[Users] --> CF[CloudFront]
    CF --> ALB[Load balancer]
    ALB --> WEB[Fargate: web]
    ALB --> API[Fargate: api]
    API --> RDS[(RDS Postgres<br/>row-level security)]
    API --> S3[(S3: Parquet, models, reports)]
    EB[EventBridge schedule] --> JOB[Fargate task: nightly detect]
    JOB --> S3
    JOB --> RDS
    API --> SM[Secrets Manager]
    API --> CW[CloudWatch logs and alarms]
```

*Profile C is a design for the presentation. It is not built and is not claimed to work.*

### 10.3 Profile B1 details (if you do AWS)

- **Network:** the security group opens only 80 and 443 to the world; SSH only from your IP or not at all (use AWS Systems Manager Session Manager if available); the database port is never opened.
- **TLS:** needs a domain pointed at the instance (reverse proxy gets a certificate) **or** CloudFront in front for a default HTTPS address. Which one you use is an open manual decision.
- **Secrets:** environment file on the instance with strict permissions, or AWS Systems Manager Parameter Store; never in git or in the image.
- **Data:** Parquet and models in the instance volume with a copy in an S3 bucket (private, encryption on, public access blocked). Daily database dump to S3 (tested restore).
- **Cost guard:** an AWS budget alarm before anything else. The credits page says new accounts get $100 in credits plus up to $100 to earn, usable for up to 6 months, and does not say what happens when they run out. Read the terms and delete the resources after the event.
- **Hardening:** non-root containers, read-only filesystem where possible, no secrets in logs, automatic OS security updates.

## 11. Non-functional targets (to be measured)

| Area | Target | How measured |
|---|---|---|
| Daily-list response | p95 under 300 ms on the demo box | load-test script, recorded |
| Nightly detect for one store | minutes, not hours | job timing in the backtest report |
| Landing page | LCP under 2.5 s on throttled mobile; stays usable without WebGL | Lighthouse report saved in `reports/perf/` |
| Smoothness | about 60 fps on a mid-range phone in `medium`, floor of 30 fps in `low` | real-phone capture with device model |
| Database size | under 300 MB for the demo snapshot | size report in export step |
| Reproducibility | clean clone to running demo in a few commands | timed run in the final audit |

## 12. Failure modes

| Failure | Effect | Mitigation |
|---|---|---|
| Venue Wi-Fi down | Cloud demo unusable | Local Docker demo; offline snapshot mode; recorded video |
| API asleep (free PaaS) | First request about a minute | Wake before demo; AWS box does not sleep |
| WebGL unsupported or slow | No 3D | `static` tier is a full 2D app |
| Bad data file | Wrong results | Quality gates, quarantine, refusal over thresholds, idempotent re-ingest |
| Credits run out | AWS bill | Budget alarm, delete resources after the event |
| Model worse than baseline | Lower precision | Gate keeps the statistical model |
| Surprise requirement | Rework | Registries: add a module, not a refactor |

## 13. Extensibility

Four registries with a documented interface each: **ingest adapters, detectors/features, objectives, views**. A new requirement becomes a new module plus config flag plus tests. Configuration is a versioned row, changeable without redeploy and audited.

## 14. Decisions and rejected alternatives

| Decision | Chosen | Rejected and why |
|---|---|---|
| Core detector | Statistical hidden-state model | Classifier: no labels; deep nets: no data to justify them |
| Sessions | Opaque server-side sessions | JWT: harder to revoke, more attack surface |
| Raw history | Parquet through DuckDB | Loading 11M rows into a free database |
| Packaging | Docker Compose | Kubernetes: far too heavy for this scope |
| AWS target | Single EC2 box first | EKS, multi-service setups: time and cost |
| Forecasting service | Own model | Amazon Forecast: closed to new customers |
| Explanations | Templates (optionally translated) | Free-form LLM text: can state wrong numbers |

## 15. What is unverified

Real data format, real accuracy, phone smoothness, AWS billing after credits, TLS route on AWS, and whether any ML component beats the baseline are all **unknown until measured**. `docs/EVIDENCE.md` records each result with its command, date and dataset.

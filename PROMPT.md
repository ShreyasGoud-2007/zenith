# PROMPT.md — Build prompts for Gemini Antigravity (v3)

Read `README.md` (what we build and why) and `RULES.md` (binding rules) first. This file is the **ordered build script**. Prompts contain no code on purpose; the agent writes it.

## How to use

1. Put `README.md`, `RULES.md`, `PROMPT.md` in an empty Git repo. Load `RULES.md` as the workspace rule in Antigravity.
2. Do the **Layer 0 manual work** below.
3. Every prompt below is in a **box**. Copy the whole box (the copy icon at the box's top-right on GitHub, or select all inside it) into a new Antigravity task. Each box already contains the short working rules. Run prompts **in order, one per task**. Never merge two.
4. After every prompt, read its Report, then run the **Gate** yourself. Move on only when it is green.
5. Items in `[square brackets]` are yours to fill. Items marked **YOU** are manual steps the agent cannot or must not do.
6. **Never paste a password, key, or connection string into the Antigravity chat or into any file that is committed.** Secrets go only in `.env` (git-ignored) and in the hosting dashboards.

---

## Start here (5 steps, in order)

1. Do the **manual checklist M1–M6** below (installs, GitHub repo, rules, data, problem text). Put the three spec files in the repo root and commit.
2. Put the official RT-01 files in `data/raw/` if you have them (never commit them).
3. In Antigravity: load `RULES.md` as the workspace rule, then copy the **Prompt 0** box.
4. Run Prompts 1 → 2 → 3 → 4 → **4B (walking skeleton)**. Do not start the frontend polish before 4B passes.
5. Then follow the order of the layers. After every prompt: read the Report, run the Gate yourself, commit.

**Minimum winning slice (protect this; build everything else only after it works):** the engine with its invariant tests; the official-format `make submit` export; Today's 20 with the sales-vs-stock chart; Login/Sign-up with invites; the landing page with a working `static` fallback; the basic verify-and-fix loop; chain-wide routing in basic form; an honest README and EVIDENCE file.

## Your manual work: master checklist (do these yourself, at these moments)

The agent cannot or must not do these. Each item says **when** (before which prompt), **how**, and **why it matters**. Tick them off as you go.

### Before you start (today)

| # | Do before | Task | Step by step | Why it is useful |
|---|---|---|---|---|
| M1 | Prompt 0 | Install tools | Install Git, Node.js LTS, Python 3.12+, `uv`, a Chromium browser, Antigravity. Windows: install WSL2 and work inside it. Then in a terminal run each tool's version command and keep the output | Prompt 0 compares these against what the project needs; missing tools stop the build later |
| M2 | Prompt 1 | Create the GitHub repository | github.com → New repository → name it → private → add no files. On your laptop: `git init`, add the remote GitHub shows you, copy `README.md`, `RULES.md`, `PROMPT.md` into the folder, `git add .`, `git commit`, `git push` | Gives version history and lets CI checks (Prompt 1) run; you can roll back any bad agent change |
| M3 | Prompt 0 | Load the rules into Antigravity | Open the repo folder in Antigravity. In its settings find where workspace rules or custom instructions go and paste the contents of `RULES.md` (exact menu names not verified; look in settings). Keep terminal command approval on | Every prompt then runs under the same binding rules (truthfulness, security, design). Approval-on stops accidental deletes or secret leaks |
| M4 | Prompt 1 | Prepare the secrets file | Prompt 1 creates `.env.example`. Copy it to `.env`. Generate the random `SESSION_SECRET` with the command that `docs/SETUP.md` (Prompt 0) gives you. Never paste real values into the chat or commit `.env` | The server refuses to start without valid settings, and secrets never reach GitHub |
| M5 | Prompt 2 | Get the real data | Log in to https://www.zenith2k26.tech/ → problem statements / datasets for RT-01 → download every data file and `evaluate.py` into `data/raw/` in the repo. Do not commit them | Real files let Prompt 2 write a verified data contract and Prompt 4B produce a real score. Without them everything runs on synthetic data |
| M6 | Prompt 2 | Save the problem text | Create `docs/problem_statement.md`, paste the RT-01 problem statement (the same text you attached to our chat) | Gives the agent the exact output format and scoring rule when `data/raw/` is empty or incomplete |

### While building Layers 1–4

| # | Do at | Task | Step by step | Why it is useful |
|---|---|---|---|---|
| M7 | After every prompt | Run the Gate yourself | Open a terminal in the repo, run the exact Gate command the prompt lists, read the output. Green → `git commit`. Red → paste the failing output back to the agent and ask it to fix, not to skip the test | The agent can report success wrongly. Your own run is the only trustworthy check |
| M8 | After Prompt 1 | Push and watch CI | `git push`, open the repo's Actions tab on GitHub, confirm the workflow runs | Proves checks work off your machine too; the automated evaluator may also see this |
| M9 | After Prompt 4B | Check the submission file | Open the file `make submit` wrote. Compare its columns and format with what `evaluate.py` or the problem statement expects. If anything looks off, tell the agent | The organisers' evaluator reads this format first. A wrong format can zero the score |
| M10 | Prompt 11 | Create the first admin | Run the `create-admin` command the agent documents; type a long passphrase at the prompt (not in a file). Store it in a password manager | Without an admin nobody can create invite codes, so nobody else can sign up |
| M11 | Prompt 15B onward | Create test users | Log in as admin → Admin → Invites → create one invite per role (manager for one store, analyst, HQ planner) and sign up through the Sign-up page in a private window | Proves invites and store isolation work as a real user would experience them |

### While building Layer 5 (frontend)

| # | Do at | Task | Step by step | Why it is useful |
|---|---|---|---|---|
| M12 | Prompts 15–22 | Review every screenshot | The agent saves screenshots (desktop and phone) in `reports/`. Open each. Ask: does it look templated? is it bright and colourful? is any text hard to read? Reply with specific complaints | You are the design judge. The agent cannot reliably see "AI slop" in its own work |
| M13 | Prompt 17, 20, 23 | Test on your real phone | Make sure phone and laptop are on the same Wi-Fi. Start the dev server so it listens on the network (the agent documents how), open the laptop's local address on the phone. Scroll the landing page, try Verify mode, note any stutter and your phone model | Headless tests cannot measure real phone smoothness. This is the only true mobile check |
| M14 | Prompt 15 | Approve fonts and colours | Look at the type and colour specimen the agent produces; confirm or request changes | These set the whole look; cheap to change now, expensive later |

### Before and during the event

| # | Do at | Task | Step by step | Why it is useful |
|---|---|---|---|---|
| M15 | Event hour 0 | Swap in real data | Put the official files into `data/raw/` (replace any earlier ones), then ask the agent to repeat Prompt 2, Prompt 4, run `make submit` and the official `evaluate.py` | First real score and first real backtest; this tells you whether the engine needs tuning |
| M16 | When announced | Paste the surprise challenge | Copy the organisers' text verbatim into Prompt 29's `[PASTE VERBATIM]` slot and run it | Keeps the new requirement inside the architecture instead of breaking it |
| M17 | Before the demo | Record a fallback video | Screen-record a full run-through on the local demo | If Wi-Fi or the laptop fails, you still show the product |
| M18 | Before submitting | Fill team details and declaration | README §13 team names and roles; README §12 AI-use declaration must be true. Confirm with the organisers that AI-written code is allowed | Honest declarations are required by the rules; false ones risk disqualification |
| M19 | Before submitting | Run the final audit | Run Prompt 31 in a **new** Antigravity session, then follow the README from a fresh clone yourself | Catches claims without evidence and setup steps that fail on a clean machine |

### Only if you do the cloud step (Layer 7, Phase B)

| # | Do before | Task | Step by step | Why it is useful |
|---|---|---|---|---|
| M20 | Prompt 26 | Create the Supabase project | supabase.com → sign up → New project → name, strong database password (save in a password manager), nearest region → wait until ready → *Connect* panel → copy the pooler connection string. Put it only in your local `.env` and later in Render. Do not use the `anon` or `service_role` keys | Gives the free Postgres database that enables row-level security |
| M21 | Prompt 27 | Deploy the API on Render | render.com → New → Web Service → connect the GitHub repo → root directory `server` → free instance → paste the environment variables from §0.3 in Render's dashboard → health check path `/healthz`. Build and start commands come from `docs/SETUP.md` | Hosts the API for a live link. Free services sleep after 15 minutes of no traffic and take about a minute to wake |
| M22 | Prompt 27 | Deploy the web app on Vercel | vercel.com → Add New → Project → import the repo → root directory `web` → set `BACKEND_URL` to the Render address → deploy. Then in Render set `ALLOWED_ORIGINS` to the Vercel address and `COOKIE_SECURE=true` | Public front door; the browser then talks to one address, so login cookies work |
| M23 | Prompt 27 | Load data and check the size | Run `export-snapshot` from your laptop with the cloud connection string in your terminal environment; read the size report; stop if it exceeds the budget | Free Supabase has 500 MB; going over breaks the project |
| M24 | Demo week | Keep it alive and backed up | Log in to the live site at least weekly (free Supabase projects pause after a week of inactivity); take the documented database export (no automatic backups on the free plan); wake Render two minutes before any live demo | Avoids a dead or empty demo |


### AWS option (Layer 7, only if you choose AWS instead of Supabase, Render and Vercel)

| # | Do before | Task | Step by step | Why it is useful |
|---|---|---|---|---|
| M25 | Prompt 27A | Create the AWS account safely | Sign up at aws.amazon.com; turn on multi-factor sign-in for the root user; do not create root access keys; create a normal admin user for daily work | The root user can do anything and cannot be recovered easily if stolen |
| M26 | Prompt 27A | Set a cost alarm first | In the AWS console open Budgets, create a monthly cost budget with an email alert at a small amount you choose. Read the Free Tier terms: the credits page says new accounts get $100 in credits plus up to $100 to earn, usable up to 6 months, and does not say what happens when they end | Avoids a surprise bill |
| M27 | Prompt 27A | Launch the instance and bucket | Follow `docs/DEPLOY_AWS.md`: create a key pair (keep the private key file out of the repo), launch a free-plan-eligible instance, open only ports 80 and 443, create a private S3 bucket with encryption and public access blocked | The agent cannot do this for you and must never receive your keys |
| M28 | Prompt 27A | Decide HTTPS route | Option 1: you have a domain, point it at the instance and the reverse proxy gets a certificate. Option 2: use CloudFront's default address. Tell the agent which one | Browsers and secure cookies need HTTPS |

> Items M1–M14 are needed for the core product (Phase A). M20–M24 (Supabase, Render, Vercel) or M25–M28 (AWS) are needed only if you deploy to the cloud. If you skip the cloud, demo from your laptop with the offline demo mode (Prompt 28).

### How to commit and push after each prompt (do this every time)

1. Run the Gate yourself and read the output. If it is red, paste the failing output back to the agent and ask it to fix the cause.
2. Paste the **bash box** under the prompt into your terminal (Git Bash, WSL or macOS/Linux terminal; PowerShell will not run these). It shows `git status`, stages everything, **refuses to commit if `.env`, `data/raw/` or a database file is staged**, then commits with the message and pushes the current branch.
3. The agent never commits or pushes; only you do.
4. First push only: if Git says no remote exists, run `git remote add origin <your GitHub repo URL>` once, then paste the box again.
5. Optional honesty trailer: add a last line such as `Co-authored-by: Gemini Antigravity` inside the message if you want the history to show AI assistance, consistent with your AI-use declaration.
6. If the agent did less than the prompt asked, edit the message to describe what the commit really contains.

**If Antigravity only did part of a prompt** (for example only wrote a document): reply in the same task with: `You stopped early. Continue with the remaining tasks T<n> to the end of the TASKS list, then run the GATE and print the FINISH report. Do not redo finished tasks.` If it keeps stopping, check whether Antigravity is in a planning mode that waits for approval (exact setting names not verified), approve the plan and tell it to continue.

## Layer map (what gets built, in plain words)

| Layer | Name | What it is | You will have afterwards | Phase |
|---|---|---|---|---|
| 0 | Environment and accounts | Your computer and online accounts prepared | Tools installed, accounts created, `.env` rules understood | A |
| 1 | Foundation | Project skeleton, quality checks, and the real data studied | Repo that fails builds when rules break; a data contract written from the real files | A |
| 2 | Storage and ingest | Database design, safe loading of data, synthetic test data | Data loaded safely, bad rows quarantined, SQLite app database | A |
| 3 | Detection engine and insight layers | The maths that decides which SKUs look phantom, plus: chain-wide vs local routing, when and why it started, what the data cannot see, and what to do after a find | Ranked lists, reasons, HQ queue, blind-spot map, backtest report, rupee estimate | A |
| 4 | Secure server | Login, permissions, store isolation, API, daily jobs, audit log | A running API where a manager can see only their store | A |
| 5 | Frontend | Bright colourful design system, 3D engine, Login/Sign-up, scroll-story landing, store twin, lists, charts, fix card, HQ queue, blind-spot map, verify mode, impact, admin | The product people see | A |
| 6 | Hardening | Speed, mobile, accessibility, tests, independent security review | Evidence that it works and is safe | A |
| 7 | Cloud | Supabase database, row-level security, Vercel + Render deployment | A live link | B |
| 8 | Demo and event day | Offline fallback, proof page, surprise-challenge prompt, maintenance prompts, final truth audit | Something you can demo even with no Wi-Fi | A/B |
| 9 | Stretch | Learned re-ranker, admin 2FA, Redis, dashboards, load tests | Extras if time remains | C |

**Phases:** A = runs on one laptop with zero accounts. B = free cloud. C = optional extras. Never start B until A is green.

---

# LAYER 0 — Environment and accounts (manual)

**What this layer is:** your machine and accounts. Nothing is coded.

### 0.1 Tools to install (YOU)

| Tool | Needed for | Notes |
|---|---|---|
| Git | version control | |
| Node.js, current LTS (check nodejs.org for 22 or 24) | web app | then run `corepack enable` so `pnpm` is available |
| Python 3.12 or newer | server and engine | |
| `uv` (Python package manager) | locked installs | install from the official Astral docs |
| Gemini Antigravity | the coding agent | sign in with your Google account |
| A Chromium browser | tests and 3D checks | |
| Docker Desktop | **optional**, nothing requires it | skip if your laptop is slow |
| Windows only | Linux-like shell | use **WSL2** and keep the repo inside the WSL filesystem. This is advice; it was not tested on your machine |

### 0.2 Accounts (YOU) — needed for different layers

| Account | Needed from | Cost | What you do |
|---|---|---|---|
| GitHub | Layer 1 | free | Create the repo (private until the event rules say public), enable Dependabot alerts |
| Supabase | Layer 7 only | free | See Layer 7 manual steps |
| Vercel | Layer 7 only | free (Hobby) | See Layer 7 |
| Render | Layer 7 only | free web service | See Layer 7 |
| Any email for demo users | Layer 4 | — | Not needed; demo users are created by a command |

There are **no third-party APIs and no API keys** needed for Phase A. The only secrets are the ones you generate yourself (below).

### 0.3 Secrets and environment values (YOU generate; agent never sees real values)

The agent creates `.env.example` with these names and dummy values. You copy it to `.env` and replace each placeholder.

| Name | Phase | What it is | Where it comes from | Secret? |
|---|---|---|---|---|
| `APP_ENV` | A,B | `development` or `production` | you type | no |
| `DATABASE_URL` | A,B | A: a local SQLite path (default is fine). B: Supabase connection string | A: leave default. B: Supabase dashboard | **yes** in B |
| `SESSION_SECRET` | A,B | random value used to sign CSRF tokens | generate 32+ random bytes (the agent documents the exact command in `docs/SETUP.md`) | **yes** |
| `DATA_DIR` | A,B | folder holding Parquet files | default is fine | no |
| `ALLOWED_ORIGINS` | A,B | exact web addresses allowed to call the API | A: `http://localhost:3000`. B: your Vercel address | no |
| `COOKIE_SECURE` | A,B | `false` locally, `true` over HTTPS | you set | no |
| `BACKEND_URL` | web, A,B | where Next.js forwards `/api` calls | A: `http://localhost:8000`. B: your Render address | no |
| First admin password | A,B | typed at a prompt when you run the create-admin command | you choose a long passphrase | **yes**, never stored in a file |

**Replacing values later (Phase A → B):** change `DATABASE_URL`, `ALLOWED_ORIGINS`, `COOKIE_SECURE`, `BACKEND_URL` in the hosting dashboards. Do not edit code. Rotate `SESSION_SECRET` by changing it in the dashboard; everyone is logged out, which is fine.

### 0.4 Antigravity safety setup (YOU)

- Keep terminal command approval on for anything that reads `.env`, touches the network, installs packages or deletes files. (Exact setting names in Antigravity were not verified; look in its settings.)
- Never put `.env` contents in a prompt. Never let the agent print it.

### 0.5 Real data (YOU)

Download the official RT-01 files and `evaluate.py` from https://www.zenith2k26.tech/ and place them in `data/raw/` once the repo exists. They are **not** committed. Also paste the RT-01 problem statement text (the one you attached to our chat earlier) into `docs/problem_statement.md`; it can be committed, since it is public task text. Check that the organisers allow committing it; if unsure, keep it out of git. If you do not have them yet, Layers 1–4 run on synthetic data and **Prompt 2 is repeated** when the real files arrive.

### 0.6 Prompt 0 — Environment check (agent)

**Copy the box below into Antigravity:**

```text
PROMPT 0 — Environment check

EXECUTION MODE: do ALL the steps below in order in this single run; do not stop after planning; do not wait for plan approval; do NOT run git commit or git push (the human does that); if something fails, fix and rerun; never claim what you did not run.

Read README.md and RULES.md first; they are binding. Work ONLY on this prompt. Before coding, list the files you will touch and your plan in at most 10 lines. Check library APIs in their real documentation or by running them; do not guess. Run the Gate commands and paste the real output. End with a Report: Done / Not done / Evidence / Risks / Next. Never claim what you did not run. If a default is not obvious, stop and ask; otherwise choose the documented default and record an ADR in docs/adr/.

Read README.md and RULES.md. Write `docs/SETUP.md` covering: tool versions required, how to check each (print the actual installed versions), the `.env` table from PROMPT.md §0.3, the exact command to generate a random secret, and how to create the first admin. Then run the version checks on this machine and report which tools are missing. Do not install anything without telling me what and why. Do not create any code yet.

Gate: the report lists real installed versions; missing tools are named.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
docs: add setup guide and environment check

Document required tool versions, the .env table and first-admin steps.
Record the versions found on this machine.
MSG
git push -u origin HEAD; }
```


---

## Preamble (paste at the start of every prompt below)

**Copy the box below if you start a fresh Antigravity session (every prompt box already contains a short version):**

```text
You are the lead engineer on "Phantom Radar" (Retail RT-01). Read README.md and RULES.md; they are binding. Work on ONLY the prompt below. Before coding, list the files you will touch and your plan in at most 10 lines. Write typed, documented, tested code. Check any library API in its real documentation or by running it; do not guess. After finishing, run the Gate commands and paste the real output. End with the Report: Done / Not done / Evidence / Risks / Next. If a default is not obvious, stop and ask; otherwise choose the documented default and record an ADR in `docs/adr/`. Never claim what you did not run.
```

---

# LAYER 1 — Foundation

**What this layer is:** the empty-but-strict project skeleton (so mistakes are caught automatically) and a written understanding of the real data (so nothing else is built on guesses).
**After it:** a repo whose checks fail when rules are broken, and `docs/DATA_CONTRACT.md`.

### Prompt 1 — Scaffold, tooling, CI

**Copy the box below into Antigravity:**

```text
PROMPT 1 — Scaffold, tooling, CI

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-1.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: A strict, working project skeleton so mistakes are caught automatically. No business logic.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create the repository layout from README section 5.4: folders server/app, server/engine, server/cli, server/migrations, server/tests, web, data/raw, data/parquet, data/samples, reports, docs/adr, docs/plans, scripts, .github/workflows. Add a .gitkeep in folders that would otherwise be empty.
T2. Backend: create server/pyproject.toml (Python >= 3.12) with runtime dependencies fastapi, uvicorn, pydantic, pydantic-settings, sqlalchemy, alembic, duckdb, numpy, pandas, pyarrow, argon2-cffi, httpx, and dev dependencies pytest, hypothesis, ruff, mypy, import-linter, pip-audit. Use uv to install and create the lockfile (uv.lock).
T3. Backend code (minimal): server/app/__init__.py, server/app/settings.py (typed settings read from environment, fail with a clear message if a required value is missing), server/app/main.py with a FastAPI app and a GET /healthz endpoint that returns no data, server/engine/__init__.py. Add server/tests/test_health.py (calls /healthz) and server/tests/test_engine_import.py (engine imports without app).
T4. Configure ruff, mypy (strict) and pytest in pyproject.toml. Configure import-linter contracts in server/.importlinter: routers -> services -> repositories/domain, and 'engine imports nothing from app'. Create the empty packages needed (server/app/routers, services, repositories, domain, security) so the contracts are meaningful.
T5. Frontend: inside web/, create a Next.js App Router project with TypeScript, Tailwind, ESLint, no src directory, using pnpm. Use create-next-app non-interactive flags (run `pnpm create next-app@latest --help` to confirm the flags). Turn on TypeScript strict mode. Add Vitest and Playwright with one trivial passing unit test and one trivial Playwright test that opens the home page. Install with pnpm so pnpm-lock.yaml exists.
T6. Create the root Makefile with REAL targets: setup (uv sync in server, pnpm install in web), dev (API on port 8000 and web on port 3000), test (pytest and vitest), lint (ruff, import-linter, eslint), typecheck (mypy, tsc), audit (pip-audit, pnpm audit). Create the targets submit, backtest, seed-synthetic, seed-real, profile, migrate as stubs that print 'not implemented yet (Prompt N)' and exit with a non-zero status, so nothing is falsely green. Do not call the stubs from test or lint.
T7. Create .env.example (names and dummy values only, one comment per variable) for: APP_ENV, DATABASE_URL, SESSION_SECRET, DATA_DIR, ALLOWED_ORIGINS, COOKIE_SECURE, BACKEND_URL. Create .gitignore covering .env, data/raw, data/parquet, *.db, *.sqlite, *.sqlite3, node_modules, .venv, __pycache__, .next, reports/*.tmp, test and coverage output. Create .editorconfig.
T8. Create .pre-commit-config.yaml (ruff, ruff-format, gitleaks, prettier) and describe in docs/SETUP.md how to install it. If docs/SETUP.md already exists from Prompt 0, only append a short section; do not recreate it.
T9. Create .github/workflows/ci.yml with jobs: lint, typecheck, test (server and web), audit (pip-audit and pnpm audit), secrets scan (gitleaks). Use pinned action versions.
T10. Prove the guard works: temporarily add an import of server.app inside server/engine, run make lint and show it FAILS, then revert the change and show lint passes.
T11. Run make setup, make lint, make typecheck and make test. Fix every failure until all pass. Record the exact installed versions of Python, uv, Node, pnpm, Next.js, FastAPI and the main tools in docs/adr/0002-versions.md.

CONSTRAINTS: No business logic. Do not create files that belong to later prompts. Do not run git commit or git push.

ACCEPTANCE (every item must be true before you stop): make lint, make typecheck and make test all pass from a clean state; the deliberate import violation made lint fail and was reverted; every file named above exists (not only docs/SETUP.md).

GATE (run each command and paste the real output): make lint typecheck test (paste the output) and the output of the deliberate failure.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
chore: scaffold monorepo with strict tooling and CI

Add server/web layout, Makefile targets, ruff, mypy strict, pytest,
import-linter layer contracts, ESLint, Vitest, Playwright, pre-commit
and GitHub Actions (lint, types, tests, audits, gitleaks).
Add .env.example and .gitignore for secrets and raw data.
MSG
git push -u origin HEAD; }
```

**YOU:** push to GitHub; confirm Actions runs.

### Prompt 2 — Data intake and contract

**Copy the box below into Antigravity:**

```text
PROMPT 2 — Data intake and contract

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-2.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Understand the real data (or the problem text if data is missing) and write it down as a contract that later prompts follow.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Check data/raw/ and docs/problem_statement.md. If data/raw/ is empty, continue in PROVISIONAL mode: derive everything only from the problem statement text; mark each unverified fact UNKNOWN. Never invent a column the statement does not mention.
T2. Create server/cli/profile.py (run with `make profile`) that uses DuckDB, read-only, to write reports/data_profile.md with: files found, row counts, column names and types, date range, number of stores, number of SKUs, grain (one row per what?), whether zero-sale days exist as rows or are missing, duplicate keys, negative values, stock distribution, share of rows with stock equal to zero, promotion coverage, store attributes and cardinalities, whether price/cost/category/location columns exist, label-file shape if any, and the SHA-256 of every file. If no data exists, the report says so and lists what the problem statement implies.
T3. Replace the profile stub in the Makefile with a real target that runs the profiler.
T4. Write docs/DATA_CONTRACT.md: canonical tables, every column with meaning, unit and nullability, how EVERY provided file is used (or why it is not), and the rules: no record is not zero, negative sales are not evidence, closed days, duplicates. Mark the document PROVISIONAL or VERIFIED at the top.
T5. If data/raw/evaluate.py exists: write docs/SCORER.md with its expected input format; run it once on a trivial dummy submission to prove it can be called; never modify it. If it does not exist, write docs/SCORER.md from the scoring rule in the problem statement and mark it UNKNOWN where unclear.
T6. Add server/tests/unit/test_profile.py that runs the profiler on a tiny in-test CSV fixture and checks the report fields.
T7. Run make profile, make lint, make typecheck, make test and fix failures.

CONSTRAINTS: No ingestion code yet. No assumed column names. Never modify files in data/raw/.

ACCEPTANCE (every item must be true before you stop): reports/data_profile.md exists; docs/DATA_CONTRACT.md and docs/SCORER.md exist and say whether they are PROVISIONAL or VERIFIED; every unknown is written as UNKNOWN with how to resolve it; tests pass.

GATE (run each command and paste the real output): make profile output; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
docs: add data profiling command and data contract

Add read-only DuckDB profiling and docs/DATA_CONTRACT.md.
Mark unverified facts as UNKNOWN (or PROVISIONAL when raw data is absent).
Record the dataset fingerprint in reports/data_profile.md.
MSG
git push -u origin HEAD; }
```

---

# LAYER 2 — Storage and ingest

**What this layer is:** where data lives and how it gets in safely. Raw history goes to Parquet files; application state (users, candidates, verdicts, audit) goes to a small database behind an interface, so Phase B can swap SQLite for Supabase without touching business code.
**After it:** loaded data, a quarantine of bad rows, and synthetic test data.

### Prompt 3 — Application database and repository interface

**Copy the box below into Antigravity:**

```text
PROMPT 3 — Application database and repository interface

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-3.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Create the app database (SQLite now, Postgres-compatible later) and repositories where every store-scoped query requires a Scope.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create server/app/domain/scope.py with a Scope value object (user id, role, allowed store ids) and server/app/domain/models.py with plain domain entities for: user, invite, access request, store, sku, candidate, verdict, stock adjustment, audit entry.
T2. Create SQLAlchemy 2 models in server/app/repositories/orm.py and an Alembic setup in server/migrations/ with an initial migration for these tables: users, user_store_access, stores, skus, invites (hashed code, role, store scope, expiry, used flag), access_requests (status pending/approved/denied), candidates (date, store, sku, score, type, reason, evidence json, onset window, cause hypotheses json, scope flag), systemic_issues, detectability, reorder_suggestions, recovery_tracking, store_health_weekly, chart_series, verdicts (append-only, enumerated reason code, idempotency key unique), stock_adjustments, filter_state, config_versions, audit_log (append-only, previous-hash and hash columns), ingest_runs, quarantine_rows, sessions (stores only a hash of the session id). Use types that work on SQLite and Postgres; no SQLite-only features. Every row has a source column (synthetic or real).
T3. Create repository interfaces in server/app/repositories/base.py (Protocols) and an SQLite adapter in server/app/repositories/sqlite.py. Every method that returns store-scoped data takes a Scope as a required argument and filters by it. There must be no method that reads store data without a Scope.
T4. Create server/app/repositories/history.py with a HistoryReader interface that reads raw history from Parquet through DuckDB (implementation can be a stub that raises NotImplementedError until Prompt 4).
T5. Remove any UPDATE or DELETE path for verdicts and audit_log in the repository layer.
T6. Make `make migrate` real: runs Alembic upgrade head against DATABASE_URL.
T7. Tests in server/tests/integration/test_scope_isolation.py: create two stores with data, then for EVERY scoped repository method assert that a Scope for store A returns nothing from store B, and that an empty Scope returns nothing. Add a test that no repository method for verdicts or audit_log can modify or delete a row.
T8. Run make migrate on a fresh SQLite file, then make lint typecheck test, and fix failures.

CONSTRAINTS: No store data may be returned without a Scope. No business logic beyond data access. Do not touch the web folder.

ACCEPTANCE (every item must be true before you stop): Migration applies to a clean database; isolation tests pass for every scoped method; verdict and audit tables have no modification path.

GATE (run each command and paste the real output): make migrate output; pytest server/tests/integration/test_scope_isolation.py; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(db): add application schema and scoped repositories

Add Alembic migrations for users, invites, access requests, candidates,
verdicts, audit log and related tables. Every store-scoped repository
method requires a Scope. Add isolation tests.
MSG
git push -u origin HEAD; }
```

### Prompt 4 — Ingest and synthetic data

**Copy the box below into Antigravity:**

```text
PROMPT 4 — Ingest and synthetic data

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-4.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Load data safely and idempotently, and generate clearly labelled synthetic data for tests and demos.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create server/app/services/ingest/ with an adapter registry (registry.py), a schema-mapping config file (config/schema_map.yaml; renamed columns are config, not code) and the first adapter that reads the files described in docs/DATA_CONTRACT.md.
T2. Implement the pipeline stages: copy the raw file immutably into data/raw_store/ named by its SHA-256; stream-validate types, ranges, dates and keys; quarantine bad rows into the quarantine_rows table with a reason; write canonical Parquet into data/parquet/; produce a data-quality report (rows in, out, quarantined, gaps, duplicates, impossible values, late or back-dated rows) into reports/ingest_<runid>.md and the ingest_runs table.
T3. Make it idempotent: re-running the same file changes nothing and says so. Add quality gates: refuse the run if the quarantine rate or the missing-day rate exceeds limits set in config; an override option exists for admins and writes an audit entry.
T4. Add upload safety helpers: size cap, content sniffing (do not trust the file extension), row and column caps, parse timeout using a separate process.
T5. Create server/cli/seed_synthetic.py (make seed-synthetic): 25 stores x 800 SKUs x 18 months with planted phantom episodes, promotions, store closures, chain-wide delists, slow movers, new SKUs, and a hidden truth file; explicit random seeds; every output and database row labelled source=synthetic. Write a small sample (3 stores, 40 SKUs, 120 days) to data/samples/ for committing.
T6. Make seed-synthetic and seed-real targets real (seed-real ingests everything in data/raw/ through the adapter).
T7. Tests in server/tests/integration/test_ingest.py: re-ingest is a no-op; a corrupt file, an oversized file, a wrong-type column, duplicate keys and a file with formula-injection cells (=, +, -, @ at the start) are rejected or quarantined with readable reasons; missing rows stay missing and are not turned into zeros.
T8. Run make seed-synthetic, make lint typecheck test, and fix failures.

CONSTRAINTS: no record must stay distinguishable from zero. Never silently coerce or drop a value. Do not write any detection logic.

ACCEPTANCE (every item must be true before you stop): Synthetic data and the committed sample exist and are labelled synthetic; hostile-file tests pass; re-ingest is a no-op; quality report is produced.

GATE (run each command and paste the real output): make seed-synthetic output; pytest server/tests/integration/test_ingest.py; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(ingest): add safe ingest pipeline and synthetic generator

Add adapter registry, schema-mapping config, quarantine, quality report,
idempotent loads and hostile-file tests. Add labelled synthetic data.
MSG
git push -u origin HEAD; }
```

### Prompt 4B — Walking skeleton (thin end-to-end slice, before any polish)

**Copy the box below into Antigravity:**

```text
PROMPT 4B — Walking skeleton (thin end-to-end slice, before any polish)

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-4B.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Something demoable exists from day one: data to engine to API to a plain page, plus a submission file in the official format.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Read docs/SCORER.md and docs/problem_statement.md and extract the exact submission format. If it is UNKNOWN, STOP and tell me what you need; do not guess.
T2. Create server/engine/baseline.py with a minimal pure-function detector: expected daily demand per SKU-store from past data only (simple rate with weekday factor), and a suspicion score that grows with the number of recorded silent days relative to expected demand. Stock-out days (on-hand zero) are not evidence. Missing rows are not zero.
T3. Create server/cli/detect_basic.py that runs the baseline for every store and day in the data (synthetic if no real data), keeps at most 20 per store per day, builds a one-line reason from templates (days silent, expected units, system stock), and writes rows to the candidates table.
T4. Create the endpoint GET /v1/stores/{store_id}/daily-list?date=... behind a STUB login (a fixed dev user, clearly marked as a stub to be replaced in Prompt 11) using the scoped repository.
T5. Create a plain web page at web/app/skeleton/page.tsx (no styling work) that lists the ranked rows for a chosen store and date from the API through the /api rewrite.
T6. Make `make submit` real: write the submission file to reports/submission.csv in the organisers' exact format (at least date, store, SKU, rank, confidence, one-line reason, in whatever order and names the scorer requires).
T7. Run the official evaluate.py on the submission if it exists in data/raw/ (otherwise a clearly named local clone of precision@20 per store-day and recall in server/engine/evaluation/local_scorer.py) and print the score.
T8. Add `make submit` and a scorer run on the synthetic sample to the CI workflow so it can never silently break.
T9. Tests: server/tests/integration/test_skeleton.py checks that the list has at most 20 rows per store per day and that the submission file has the required columns. Run make lint typecheck test.

CONSTRAINTS: No 3D, no styling, no extras. Every later layer replaces a stub; it must never break this path.

ACCEPTANCE (every item must be true before you stop): make submit followed by the scorer prints a score; the plain page opens and shows ranked rows; at most 20 per store per day; CI runs it.

GATE (run each command and paste the real output): make submit output; the scorer output; a note of where the plain page is and how to open it.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat: add end-to-end walking skeleton with make submit

Thin path from data to engine to API to a plain page, plus a submission
file in the organisers' format. Evaluate step runs end to end.
MSG
git push -u origin HEAD; }
```

---

# LAYER 3 — Detection engine

**What this layer is:** the brain. Pure maths with no web or database code. It estimates how much each SKU *should* have sold, tracks how suspicious each silent SKU has become, explains why, picks at most 20 per store, and measures itself honestly.
**After it:** a backtest report, ranked lists, rupee arithmetic.

### Prompt 5 — Expected demand

**Copy the box below into Antigravity:**

```text
PROMPT 5 — Expected demand

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-5.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: For each store, SKU and day, estimate the units that would have sold if stock were really there.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create server/engine/demand.py as pure functions (no I/O, no clock): a shrunk SKU-store rate (shrink toward peer stores and the chain when history is thin), weekday factors by store format, promotion lift, a slow trend, and negative-binomial dispersion estimated from data.
T2. Fit using past data only. Refit every N days (N from the config object). Exclude stock-out days and already-suspicious stretches from fitting.
T3. Add a cold-start rule: when a SKU-store has too little history, return an abstain flag instead of a number.
T4. Create server/engine/config.py with one config dataclass holding every parameter and its default; no magic numbers elsewhere.
T5. Process one store at a time with a first pass that computes chain-wide signals, to keep memory small.
T6. Property tests with hypothesis in server/tests/property/test_demand.py: scaling all sales by k scales expected demand by k; adding a promo flag never lowers expected demand on promo days; a brand-new SKU abstains; results do not change if data from the future is changed.
T7. Replace the baseline's demand part in server/engine/baseline.py with this module (keep make submit passing), then run make lint typecheck test make submit.

CONSTRAINTS: No I/O in the engine. No future data. No magic constants.

ACCEPTANCE (every item must be true before you stop): Property tests pass; make submit still runs; the engine imports nothing from server.app.

GATE (run each command and paste the real output): pytest server/tests/property/test_demand.py; make lint typecheck test; make submit.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(engine): add expected-demand model

Shrinkage rate, weekday and format factors, promo lift, negative-binomial
dispersion, cold-start abstention. Past data only. Property tests.
MSG
git push -u origin HEAD; }
```

### Prompt 6 — Suspicion filter and causality tests

**Copy the box below into Antigravity:**

```text
PROMPT 6 — Suspicion filter and causality tests

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-6.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Track, per SKU-store and day, how suspicious a silent record is, and prove the list never uses future data.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create server/engine/filter.py: a two-state hidden model (healthy to phantom with a small daily hazard from config). A recorded sale or a genuine stock-out resets the state; missing or closed days add only the hazard. Work in log-odds for numerical stability.
T2. Provide two modes with identical results: incremental (update saved state with one new day) and full replay. State must be serialisable (to the filter_state table).
T3. Wire the filter into server/engine/pipeline.py and the CLI so make submit uses it; keep it passing.
T4. Write the four mandatory tests under server/tests/causality/: (1) causality: for many random days and seeds, perturb all data on or after day t and assert the day-t list is unchanged; (2) incremental equals replay exactly; (3) removing a row (making it no record) never raises a score; (4) a day with on-hand stock of zero is never phantom evidence.
T5. Run make lint typecheck test make submit and fix failures.

CONSTRAINTS: Deterministic, numerically stable (no NaN propagation), no future data.

ACCEPTANCE (every item must be true before you stop): All four tests pass with real output; make submit still runs.

GATE (run each command and paste the real output): pytest server/tests/causality -v; make lint typecheck test; make submit.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(engine): add suspicion filter with causality tests

Two-state hidden model with incremental and replay modes. Tests for
causality, incremental equals replay, no-record and stock-out immunity.
MSG
git push -u origin HEAD; }
```

### Prompt 7 — Evidence, typology and reasons

**Copy the box below into Antigravity:**

```text
PROMPT 7 — Evidence, typology and reasons

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-7.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Explain each candidate with measurable evidence and give it a type.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create server/engine/features.py: a registry of evidence features: days silent on recorded days, expected lost units, days of cover, peer-store sales ratio, chain-wide trend, frozen stock (on-hand never changes), replenishment gap, promotion overlap, and sibling or substitute uplift only if a category column exists. A feature whose input column is missing is disabled and logged, never faked.
T2. Create server/engine/typology.py: classify into phantom, misplaced, delisted_or_range, demand_drop, data_gap or insufficient_evidence, each returning the evidence values that triggered it. Misplaced is labelled a hypothesis.
T3. Create server/engine/reasons.py: build one-line reasons (at most 160 characters) from templates only, never free text.
T4. Store evidence and type in the candidates table through the repository and show the reason in the skeleton page.
T5. Tests in server/tests/unit/test_typology.py: each reason can be recomputed from the stored evidence values; each type has at least three synthetic cases; unknown situations return insufficient_evidence; disabled features are logged.
T6. Run make lint typecheck test make submit.

CONSTRAINTS: Evidence only from measured data. Never fabricate a feature.

ACCEPTANCE (every item must be true before you stop): Typology and reason tests pass; submission still valid.

GATE (run each command and paste the real output): pytest server/tests/unit/test_typology.py; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(engine): add evidence features, typology and reasons

Feature registry, type classification with cited evidence and
template-built reason strings. Missing inputs disable features.
MSG
git push -u origin HEAD; }
```

### Prompt 8 — Budget optimiser

**Copy the box below into Antigravity:**

```text
PROMPT 8 — Budget optimiser

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-8.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Choose at most 20 items per store per day.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create server/engine/optimise.py with an objective registry: benchmark (top 20 by score, deterministic tie-break) and business (only if price and margin columns exist: expected margin divided by check minutes, with a category-diversity cap).
T2. Add a minimum-confidence floor from config; unfilled slots stay empty.
T3. Add chain-wide-drop demotion as a config switch (a simple rule now; Prompt 7A refines it).
T4. Use the optimiser in the CLI and make submit.
T5. Property tests in server/tests/property/test_optimise.py: never more than 20; deterministic; raising one score never lowers its rank; business mode with equal margins equals benchmark mode.
T6. Run make lint typecheck test make submit.

CONSTRAINTS: No more than 20 per store per day, ever.

ACCEPTANCE (every item must be true before you stop): Property tests pass; submission still valid.

GATE (run each command and paste the real output): pytest server/tests/property/test_optimise.py; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(engine): add budget optimiser

Benchmark and business objectives, minimum-confidence floor, at most 20
per store per day, deterministic ordering. Property tests.
MSG
git push -u origin HEAD; }
```

### Prompt 9 — Evaluation and backtest harness

**Copy the box below into Antigravity:**

```text
PROMPT 9 — Evaluation and backtest harness

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-9.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: One trustworthy way to judge every change.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create server/engine/evaluation/ with: an adapter that runs the official evaluate.py unmodified if present (otherwise the clearly named local clone of precision@20 per store-day and recall), a rolling-origin backtest runner, and bootstrap confidence intervals.
T2. Add baselines under identical rules: longest silence, rate times silence, fixed 7 days.
T3. Add per-layer ablations (turn each engine feature off and report the change) and stress scenarios (chain-wide drops, promotion-heavy periods, low-volume stores, missing-data bursts) and a per-store breakdown.
T4. Make `make backtest` real: write reports/backtest_<commit>_<datasetHash>.md and .json with seeds, config, timings and peak memory, and append the headline numbers to docs/EVIDENCE.md with the command, date and dataset name.
T5. Parameters may be chosen only on earlier windows; the final test window is used once per report. Enforce this in code (the runner refuses to tune on the final window).
T6. Tests in server/tests/unit/test_backtest.py: the runner uses only past data for each fold; the report names the dataset as synthetic or real.
T7. Run make backtest on synthetic data, then make lint typecheck test.

CONSTRAINTS: No tuning on the final test window. Synthetic results must say synthetic.

ACCEPTANCE (every item must be true before you stop): A report exists with baselines, ablations and intervals; EVIDENCE.md updated; tests pass.

GATE (run each command and paste the real output): make backtest output; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(eval): add backtest and evaluation harness

Rolling-origin backtest, baselines, ablations, stress cases and a
report stamped with commit and dataset hash. Official scorer adapter.
MSG
git push -u origin HEAD; }
```

### Prompt 10 — Impact calculator

**Copy the box below into Antigravity:**

```text
PROMPT 10 — Impact calculator

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-10.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Annual rupees recovered, shown as arithmetic with honest uncertainty.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create server/engine/impact.py (pure): inputs tagged assumption or data-derived: episodes per year from the backtest at the achieved precision, units per day, price, margin, recovered days per catch, substitution rate, checks per year, minutes per check, wage. If price or margin are not in the data they are explicit assumptions.
T2. Add a Monte-Carlo range with a fixed seed over stated uncertainty bands and a sensitivity table.
T3. Write docs/IMPACT.md with the formula and a worked example.
T4. Property tests in server/tests/property/test_impact.py: zero precision gives zero benefit; benefit is monotonic in precision; every check costs money, not only true ones.
T5. Run make lint typecheck test.

CONSTRAINTS: Every number traces to an input; assumptions are labelled.

ACCEPTANCE (every item must be true before you stop): Tests pass; docs/IMPACT.md explains the arithmetic.

GATE (run each command and paste the real output): pytest server/tests/property/test_impact.py; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(impact): add rupee-impact calculator

Editable assumptions, Monte-Carlo range and sensitivity table.
Property tests on monotonicity and check cost.
MSG
git push -u origin HEAD; }
```

**Run Prompts 7A–7D after Prompt 10, then re-run Prompt 9 so the backtest includes their ablations. Prompt 8's chain-drop demotion is a simple rule; 7A refines it.**

### Prompt 7A — Systemic router (pillar P1)

**Copy the box below into Antigravity:**

```text
PROMPT 7A — Systemic router (pillar P1)

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-7A.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Decide whether a silence is one store's problem or the chain's, and route chain-wide ones to an HQ queue.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create server/engine/systemic.py (pure): for each SKU and day, compute the share of stocking stores whose suspicion is high and how long it has lasted; mark systemic when both exceed thresholds learned only on earlier windows (store the thresholds in the config object).
T2. Systemic items are removed from store lists and written to the systemic_issues table with affected stores, start date and combined expected lost units. Add a config switch for this demotion.
T3. Update the optimiser and CLI to use it; keep make submit working.
T4. Tests in server/tests/unit/test_systemic.py: a systemic item never also appears in a store list; a single-store problem is never marked systemic; a SKU stocked in few stores is judged only against stores that stock it.
T5. Add the on/off ablation to the backtest report; the switch defaults to ON only if it is neutral or better on earlier windows.
T6. Run make backtest make lint typecheck test.

CONSTRAINTS: Thresholds learned on earlier windows only. No change to benchmark scoring unless the ablation justifies it.

ACCEPTANCE (every item must be true before you stop): Tests pass; the ablation is in the report.

GATE (run each command and paste the real output): pytest server/tests/unit/test_systemic.py; make backtest; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(engine): route systemic issues to an HQ queue

Detect chain-wide silences, keep them out of store lists and record
affected stores. Ablation recorded in the backtest.
MSG
git push -u origin HEAD; }
```

### Prompt 7B — Onset and cause hypotheses (pillar P2)

**Copy the box below into Antigravity:**

```text
PROMPT 7B — Onset and cause hypotheses (pillar P2)

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-7B.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Estimate roughly when a phantom began and give ranked cause hypotheses.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create server/engine/onset.py (pure): an onset interval (earliest plausible and most likely date) from the filter posterior over the run of recorded silent days, plus expected units lost since onset.
T2. Create server/engine/causes.py (pure): rules that return hypotheses with their evidence values: receiving_or_putaway (a stock increase shortly before onset with no matching sales; disabled automatically if deliveries cannot be seen in the data), transposition_or_misshelf (sibling SKU uplift at onset; disabled if no category field), record_frozen, unexplained_loss_or_damage.
T3. Store onset and hypotheses in the candidates table; never use them to change the benchmark ranking.
T4. Tests in server/tests/unit/test_onset_causes.py using planted synthetic cases: each cause is classified as designed; with deliveries hidden the receiving hypothesis never fires; onset interval contains the planted onset in most cases (report the rate as synthetic-only).
T5. Run make lint typecheck test make submit.

CONSTRAINTS: Hypotheses are never described as findings. They do not affect precision@20 ranking.

ACCEPTANCE (every item must be true before you stop): Tests pass and the hit rate is reported as synthetic-only.

GATE (run each command and paste the real output): pytest server/tests/unit/test_onset_causes.py; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(engine): add onset estimate and cause hypotheses

Onset interval, units lost since onset and rule-based cause
hypotheses, auto-disabled when inputs are missing.
MSG
git push -u origin HEAD; }
```

### Prompt 7C — Detectability and blind spots (pillar P3)

**Copy the box below into Antigravity:**

```text
PROMPT 7C — Detectability and blind spots (pillar P3)

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-7C.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Say which SKU-store pairs sales data cannot catch quickly.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create server/engine/detectability.py (pure): days-to-detect per SKU-store (silent days needed for the score to reach the listing floor), a blind-spot flag above a configured limit, and a suggested cycle-count cadence.
T2. Compute a coverage statistic: the share of SKU-stores detectable within 14 days.
T3. Persist results in the detectability table through the repository.
T4. Property tests in server/tests/property/test_detectability.py: higher expected demand never increases days-to-detect; a brand-new SKU is a blind spot.
T5. Run make lint typecheck test.

CONSTRAINTS: A coverage statement only; never presented as a detection claim.

ACCEPTANCE (every item must be true before you stop): Tests pass; coverage number appears in the backtest report.

GATE (run each command and paste the real output): pytest server/tests/property/test_detectability.py; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(engine): add detectability and blind-spot map data

Days-to-detect per SKU-store, blind-spot flag and cycle-count cadence.
MSG
git push -u origin HEAD; }
```

### Prompt 7D — Fix closure and recovery tracking (pillar P4, P5)

**Copy the box below into Antigravity:**

```text
PROMPT 7D — Fix closure and recovery tracking (pillars P4 and P5)

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-7D.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Turn a confirmed find into a fix and measure whether sales really came back.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create server/engine/closure.py (pure) and server/app/services/closure_service.py: on a confirmed phantom verdict write a stock_adjustments row, reset the SKU-store filter state, and compute a reorder suggestion = expected demand x lead time (lead time is a stated, editable assumption in the config).
T2. Track sales after the fix against expected demand in the recovery_tracking table to produce a measured recovery with an interval. Never expose measured recovery before the configured minimum number of confirmed fixes.
T3. Create the store-health aggregation (phantom-rate estimate with uncertainty, trend, cause mix, blind-spot count) into store_health_weekly and a weekly digest builder.
T4. Implement the undo window: reversing a verdict within the window reverses the adjustment and the reset.
T5. Tests in server/tests/integration/test_closure.py: a scripted synthetic simulation where fixed items resume selling shows measured recovery close to the planted truth (report as synthetic); non-phantom verdicts never change stock; undo restores state.
T6. Run make lint typecheck test.

CONSTRAINTS: Never display measured recovery below the minimum number of fixes. Estimates are labelled estimates.

ACCEPTANCE (every item must be true before you stop): Simulation and undo tests pass.

GATE (run each command and paste the real output): pytest server/tests/integration/test_closure.py; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(engine): add fix closure and recovery tracking

Stock adjustment and reorder suggestion on confirmed phantoms, measured
recovery tracking and store health aggregates.
MSG
git push -u origin HEAD; }
```

---

# LAYER 4 — Secure server

**What this layer is:** the rules about who can see what. Login, sessions, permissions, the API, the daily job and the audit trail.
**After it:** an API on port 8000 where a store manager can read only their own store, proven by tests.

### Prompt 11 — Security core

**Copy the box below into Antigravity:**

```text
PROMPT 11 — Security core

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-11.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Real authentication, authorisation, sessions, invites and the audit chain, replacing the stub login.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create server/app/security/passwords.py: Argon2id hashing (record chosen parameters in docs/adr/0004-argon2.md), common-password rejection, constant-time compare.
T2. Create server/app/security/sessions.py: opaque random 256-bit session ids; store only a hash in the sessions table; cookie HttpOnly, Secure when HTTPS, SameSite=Lax; idle and absolute timeouts; new id on login; revoke on logout and on password change.
T3. Create server/app/security/lockout.py and rate_limit.py: lockout with back-off after failed logins; in-process rate limits for login, sign-up, invite, reset, upload and export (document that this protects a single instance only). Uniform responses so account existence is not revealed.
T4. Create server/cli/create_admin.py (`python -m server.cli create-admin`): asks for the password at a prompt (never an argument or env var).
T5. Create server/app/services/access_service.py: admin creates single-use invite codes bound to a role and store scope with expiry (store only a hash); sign-up with a valid invite creates the account with exactly that scope; access requests stay pending and grant nothing until an admin approves and assigns scope; admin-issued one-time password-reset link (no email service). Nobody can choose their own role or store.
T6. Create server/app/security/csrf.py: require a custom header and check Origin on every state-changing request.
T7. Create server/app/security/policy.py: central deny-by-default policy mapping route to role and store scope, used by a FastAPI dependency; the request's Scope is built only from server records, never from the body.
T8. Create middleware for security headers (CSP without unsafe-inline for scripts, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, frame-ancestors none, HSTS when HTTPS) and request size limits.
T9. Create server/app/security/audit.py: append-only hash-chained audit writer and `python -m server.cli verify-audit`.
T10. Replace the stub login from Prompt 4B with the real one; keep make submit and the skeleton page working.
T11. Tests under server/tests/security/: cross-store read blocked; brute force locks; CSRF-less POST rejected; headers present; session fixation prevented; invite reuse and expiry fail; access request grants nothing until approved; tampering with an audit row is detected; no secret appears in logs.
T12. Run make lint typecheck test and fix failures.

CONSTRAINTS: Role and store ids never come from the request body. No secrets in logs. Never disable a control to make a test pass.

ACCEPTANCE (every item must be true before you stop): All security tests pass; stub login is gone; audit verify works.

GATE (run each command and paste the real output): pytest server/tests/security -v; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(security): add sessions, invites, RBAC and audit chain

Argon2id, server-side sessions, invite-only sign-up, CSRF checks,
security headers, rate limits and a hash-chained audit log with tests.
MSG
git push -u origin HEAD; }
```

### Prompt 12 — API

**Copy the box below into Antigravity:**

```text
PROMPT 12 — API

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-12.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: A thin, versioned, documented API.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create server/app/routers/ and server/app/services/ for /v1: auth (login, logout, me, signup-with-invite, access-request, password-reset-with-link); stores (scoped list); daily-list (store, date, objective); candidate detail with evidence; SKU time series (sales vs stock, promo flags, window); verdict create (idempotency key, append-only); impact (get and recalc with overrides); model-lab summaries; insights (HQ systemic queue, blind-spot map, store health and digest, fix card and reorder suggestion); admin (users, invites, approvals, uploads, ingest runs, config versions, audit, data health, run-detect-now); CSV export; /healthz and /readyz returning no data.
T2. All request models forbid unknown fields; all response schemas are explicit allow-lists; pagination caps; one error model; never return ORM objects.
T3. The daily-list endpoint enforces at most 20 and a stable order. The verdict endpoint writes the verdict and, in one transaction, creates a stock adjustment and queues a state reset only when the verdict confirms a phantom.
T4. Export the OpenAPI schema to docs/openapi.json and add a CI check that it is up to date.
T5. Tests in server/tests/integration/test_api_*.py: for EVERY endpoint test no session, wrong role, wrong store, malformed body, oversize body and unknown field.
T6. Run make lint typecheck test.

CONSTRAINTS: No business logic in routers. No SQL in routers.

ACCEPTANCE (every item must be true before you stop): Negative tests pass for every endpoint; OpenAPI file committed.

GATE (run each command and paste the real output): pytest server/tests/integration -v; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(api): add versioned API with scoped endpoints

Routers, services and allow-list schemas for lists, charts, verdicts,
insights and admin. Negative tests on every endpoint.
MSG
git push -u origin HEAD; }
```

### Prompt 13 — Jobs and feedback loop

**Copy the box below into Antigravity:**

```text
PROMPT 13 — Jobs and feedback loop

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-13.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Daily operation without human steps.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create CLI commands under server/cli/: ingest, detect (loads saved filter state, applies the new day, writes candidates and chart series), backtest, export-snapshot.
T2. Add admin run-now through a background task with a per-store lock and a timeout; jobs are idempotent and resumable.
T3. Verdict handler: reset the SKU-store state, store the label and reason code, trigger fix closure (Prompt 7D). Conflict rule: the latest verdict by the more senior role wins and history is kept.
T4. Tests in server/tests/integration/test_jobs.py: running detect twice gives identical output; interrupting mid-run then rerunning recovers; a scripted three-day simulation where verdicts change tomorrow's list.
T5. Run make lint typecheck test make submit.

CONSTRAINTS: Idempotent. No secrets in job logs.

ACCEPTANCE (every item must be true before you stop): Job tests and the three-day simulation pass.

GATE (run each command and paste the real output): pytest server/tests/integration/test_jobs.py; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(jobs): add ingest and detect jobs with feedback loop

Idempotent CLI jobs, saved filter state, verdict handling and a
three-day simulation test.
MSG
git push -u origin HEAD; }
```

### Prompt 14 — Logging and audit views

**Copy the box below into Antigravity:**

```text
PROMPT 14 — Logging and health counters

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-14.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Visibility without leaking secrets.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Add structured JSON logging with request ids and no secrets or personal data (server/app/logging.py).
T2. Add a test that scans captured logs for secret-like patterns (session ids, passwords, connection strings) and fails the build if found.
T3. Add simple counters on GET /v1/admin/health: requests, failures, job durations, quarantine rate, auth failures.
T4. Run make lint typecheck test.

CONSTRAINTS: No secrets or personal data in logs.

ACCEPTANCE (every item must be true before you stop): Log-scan test passes; health endpoint is admin-only.

GATE (run each command and paste the real output): pytest -k logscan; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(obs): add structured logging and health counters

JSON logs without secrets and a test that fails on secret patterns.
MSG
git push -u origin HEAD; }
```

### Prompt 14B — Containerise (Docker Compose)

**Copy the box below into Antigravity:**

```text
PROMPT 14B — Containerise (Docker Compose)

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-14B.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Anyone, including an evaluator, can start the whole product with one command, and the same images can later run on AWS.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md, docs/ARCHITECTURE.md).
T1. Create server/Dockerfile and web/Dockerfile: multi-stage builds, non-root user, no secrets baked in, pinned base image versions, minimal runtime layers, a HEALTHCHECK that calls /healthz for the API.
T2. Create compose.yaml with services web and api and a named volume for the SQLite database and Parquet data. Add a profile `postgres` that adds a postgres:16 service with a volume, not exposed outside the Compose network. Only the web port is published.
T3. Read all settings from environment (an .env file), never from the image. Add `.dockerignore` files so .env, data/raw, node_modules and caches are never copied into images.
T4. Add make targets: `docker-up`, `docker-down`, `docker-test` (run the server test suite inside the api image).
T5. Add a one-command demo path in docs/SETUP.md: cp .env.example .env, edit secrets, `make docker-up`, `make seed-synthetic` inside the container, open the web address.
T6. Add a CI job that builds both images and runs a container smoke test against /healthz.
T7. Run docker build and docker compose up, hit /healthz through the web port, run `make docker-test`, then `docker compose down`. If Docker is not installed on this machine, say so and do everything that does not need it; do not pretend it ran.

CONSTRAINTS: No secrets in images or git. Containers run as non-root. The database port is never published.

ACCEPTANCE (every item must be true before you stop): Images build; compose starts; /healthz answers through the web container; tests pass in the container (or the report says Docker was unavailable).

GATE (run each command and paste the real output): docker compose ps; curl of /healthz; make docker-test output.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
chore(docker): add Dockerfiles and Compose setup

Multi-stage non-root images, compose with optional Postgres profile,
dockerignore files, make targets and a CI image build with smoke test.
MSG
git push -u origin HEAD; }
```

---

# LAYER 5 — Frontend (the first impression)

**What this layer is:** everything the judges see. A bright, warm, retail-native visual language (README §7: "The Shadow Shelf"), one persistent 3D scene behind the pages, a scroll-driven story, then the real product. It must also work as a plain, fast 2D app when 3D is unavailable.
**After it:** landing story, Login and Sign-up, store twin, Today's 20, SKU chart, fix card, HQ queue, blind-spot map, store health, verify mode, impact, model lab, admin.

**Design review step (applies to every visual prompt):** after building, capture screenshots (desktop 1440×900 and phone 390×844) and write a short critique against README §7.2 (anti-slop rules) and §7.3 (colour). List anything that looks templated and fix it before reporting. **YOU** also look at every screenshot; reject anything that feels generic and say why in the next prompt.

### Prompt 15 — Design system and app shell

**Copy the box below into Antigravity:**

```text
PROMPT 15 — Design system and app shell

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-15.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: A bright, tokenised design system and an app shell wired to the real API.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create web/lib/tokens.ts and CSS variables from README section 7.3 (colours) and 7.4 (type). Load Bricolage Grotesque, DM Sans and JetBrains Mono with next/font (self-hosted); record each font licence in docs/adr/0003-fonts-colour.md.
T2. Create scripts/contrast_check.ts (run with `pnpm contrast`) that computes WCAG contrast for every text/background token pair and exits non-zero below 4.5:1 (3:1 for large text and UI). Add it to make lint and CI. Adjust token values if needed and record the final values in the ADR.
T3. Choose one open-licence icon set (record its licence) and create web/components/ui/Icon.tsx with one stroke weight.
T4. Create restyled Radix-based primitives and retail components in web/components/retail/: PriceTagRow (shelf-edge list row), BarcodeDivider, StampLabel (type label), StickerBadge, TapeStrip.
T5. Generate a typed API client from docs/openapi.json into web/lib/api/; set up TanStack Query; implement cookie-session auth with the CSRF header; role route guards; error boundaries; skeletons matching final layout; app shell with store switcher; configure Next.js rewrites so /api goes to BACKEND_URL.
T6. Replace the skeleton page's plain list with the shell (keep it reachable).
T7. Tests: Vitest for tokens and guards; Playwright for login and route guard behaviour.
T8. Design review: take screenshots at 1440x900 and 390x844 into reports/screens/, write a short critique against README sections 7.2 (anti-slop rules) and 7.3 (colour), and fix anything that looks templated before reporting.
T9. Run make lint typecheck test.

CONSTRAINTS: Light theme only. No gradients except same-hue tonal steps; no purple, violet or indigo; no glassmorphism; no emoji. No secrets in the bundle; no tokens in browser storage.

ACCEPTANCE (every item must be true before you stop): Contrast script passes in CI; login and guards work end to end; screenshots and critique exist.

GATE (run each command and paste the real output): pnpm contrast output; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(web): add design system and app shell

Colour and type tokens with a contrast check in CI, retail components,
typed API client, auth flow and route guards.
MSG
git push -u origin HEAD; }
```

### Prompt 15B — Login and Sign-up pages

**Copy the box below into Antigravity:**

```text
PROMPT 15B — Login and Sign-up pages

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-15B.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Designed Login, Sign-up (invite code or access request), pending and reset screens.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create web/app/(auth)/login, signup, pending and reset-password pages using the design system.
T2. Split layout: a live miniature shelf scene (instanced, cheap, honours quality tiers; on phones it becomes a short banner) beside the form.
T3. Forms: labels (not placeholders only), visible focus, show/hide password, field-level errors, password-manager friendly, helpful rate-limit and lockout messages that do not reveal whether an account exists. The client never sends a role or store id.
T4. Sign-up: invite code field plus an alternative request-access form; show the pending-approval screen after a request.
T5. Playwright tests: a valid invite signs up with exactly its scope; a reused or expired invite fails; an access request creates a pending record that cannot log in; screenshots at both viewports.
T6. Design review: take screenshots at 1440x900 and 390x844 into reports/screens/, write a short critique against README sections 7.2 (anti-slop rules) and 7.3 (colour), and fix anything that looks templated before reporting.
T7. Run make lint typecheck test.

CONSTRAINTS: All server rules from Prompt 11 apply.

ACCEPTANCE (every item must be true before you stop): Tests pass; pages look designed, not default.

GATE (run each command and paste the real output): Playwright output; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(web): add login and sign-up pages

Invite-code sign-up, access request, pending and reset screens with
end-to-end tests.
MSG
git push -u origin HEAD; }
```

### Prompt 16 — 3D engine layer

**Copy the box below into Antigravity:**

```text
PROMPT 16 — 3D engine layer

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-16.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: One persistent 3D canvas that is smooth by construction.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create web/three/Stage.tsx: one React Three Fiber canvas in the root layout, fixed behind content, with a scene registry (web/three/scenes/index.ts) and scene state updated through refs (no per-frame React state).
T2. Create web/lib/motion.ts: Lenis integrated with GSAP ScrollTrigger on ONE animation loop (Lenis drives ScrollTrigger); scroll progress exposed as a ref; scroll-linked flat background colour wipes using CSS variables (README 7.3).
T3. Create web/three/quality.ts: tiers high, medium, low, static chosen from hardware hints, then a frame-time monitor that downgrades (pixel-ratio cap, instance count, no postprocessing, then static). Add a hidden debug panel (press D) to force a tier and show frame time and draw calls.
T4. Create procedural geometry and materials only: clay material (matte, soft studio light, cheap contact shadows; no heavy shadow maps on low), the phantom look (box fades while its soft shadow and a dotted outline remain, via an outline shader and a shadow plane), an instanced shelf generator, a camera-path helper.
T5. Handle lifecycle: dispose geometries and textures on unmount, pause when the tab is hidden, on-demand frame loop when idle, poster fallback without WebGL, honour prefers-reduced-motion.
T6. Explain every shader in docs/ARCHITECTURE.md.
T7. Playwright test: the page loads with zero console errors in each tier; screenshots at both viewports. Note that headless Chromium uses software rendering so its numbers are pessimistic.
T8. Design review: take screenshots at 1440x900 and 390x844 into reports/screens/, write a short critique against README sections 7.2 (anti-slop rules) and 7.3 (colour), and fix anything that looks templated before reporting.
T9. Run make lint typecheck test.

CONSTRAINTS: No per-frame React state. No unbounded allocation in the frame loop.

ACCEPTANCE (every item must be true before you stop): Debug overlay works; tier downgrade demonstrated by throttling; zero console errors.

GATE (run each command and paste the real output): Playwright output; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(web): add 3D engine layer with quality tiers

Persistent canvas, Lenis with ScrollTrigger, clay and phantom
materials, auto-downgrading tiers and static fallback.
MSG
git push -u origin HEAD; }
```

### Prompt 17 — Scroll-story landing

**Copy the box below into Antigravity:**

```text
PROMPT 17 — Scroll-story landing

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-17.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: The first impression: a bright nine-act scroll story.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. FIRST open each URL in README section 7.7 in a browser, note the signature interaction in docs/adr/0001-motion-references.md, and state what is borrowed as a technique and what is original. Copy no assets, layouts, code or branding.
T2. Create web/app/page.tsx and web/app/(landing)/acts/Act0..Act8.tsx implementing the nine acts in README 7.5, with flat colour wipes between acts driven by scroll.
T3. Write short, concrete copy using the RT-01 example and figures from the synthetic sample (labelled synthetic). Real DOM text must be readable before the 3D boots.
T4. The static tier must be a designed scroll page with CSS wipes and still imagery, not a broken page. Every beat must read well at 390 px width. No auto-playing audio. No real dataset content on the public page.
T5. Write a Playwright scroll script that scrolls through every act, fails on console errors and saves per-act screenshots at both viewports.
T6. Run Lighthouse (performance and accessibility) for desktop and throttled mobile, save the reports to reports/perf/, and record frame times with browser and device in docs/EVIDENCE.md. List any misses honestly.
T7. Design review: take screenshots at 1440x900 and 390x844 into reports/screens/, write a short critique against README sections 7.2 (anti-slop rules) and 7.3 (colour), and fix anything that looks templated before reporting.
T8. Run make lint typecheck test.

CONSTRAINTS: Nothing animated without meaning. No dark sections, no gradients.

ACCEPTANCE (every item must be true before you stop): Scroll script passes with zero console errors; Lighthouse files saved; screenshots exist.

GATE (run each command and paste the real output): Playwright scroll output; Lighthouse report paths.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(web): add scroll-story landing page

Nine-act story with colour wipes, readable DOM text, static tier and
recorded Lighthouse and frame-time evidence.
MSG
git push -u origin HEAD; }
```

**YOU:** open it on your phone, note any stutter with the phone model.

### Prompt 18 — Store twin (command centre)

**Copy the box below into Antigravity:**

```text
PROMPT 18 — Store twin (command centre)

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-18.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: The same 3D language inside the product.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create web/app/(app)/stores/[id]/twin/page.tsx and web/three/scenes/StoreTwin.tsx: one instanced shelf wall for the selected store; solid clay colour for confirmed stock, outline-and-shadow for suspicion with intensity from the score.
T2. Hover or tap shows a SKU card; selecting flies the camera and opens the detail drawer; filters for type, category and score; the top 20 pulse gently.
T3. Provide the same information as an accessible list with a keyboard path to every SKU.
T4. Update instance attributes in place; never recreate geometry. Capture frame times with 800 instances.
T5. Playwright tests: select a SKU by keyboard; a cross-store URL shows an error state with no data.
T6. Design review: take screenshots at 1440x900 and 390x844 into reports/screens/, write a short critique against README sections 7.2 (anti-slop rules) and 7.3 (colour), and fix anything that looks templated before reporting.
T7. Run make lint typecheck test.

CONSTRAINTS: About 800 instances must stay smooth on the medium tier.

ACCEPTANCE (every item must be true before you stop): Tests pass; frame-time capture saved.

GATE (run each command and paste the real output): Playwright output; frame-time file path.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(web): add store twin command centre

Instanced shelf wall with selection, filters and an accessible list.
MSG
git push -u origin HEAD; }
```

### Prompt 19 — Today's 20, SKU detail and fix card

**Copy the box below into Antigravity:**

```text
PROMPT 19 — Today's 20, SKU detail and fix card

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-19.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: The core deliverable, done beautifully.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create web/app/(app)/stores/[id]/today/page.tsx: a virtualised list of PriceTagRow items showing rank, SKU, score (tooltip explains it; not called a probability unless calibration evidence exists), type stamp, one-line reason, system stock, onset estimate and units lost since onset, and the cause hypothesis labelled hypothesis.
T2. Create the detail drawer with the sales-vs-stock chart (ECharts: daily units, on-hand line, promo bands, expected vs actual, silent days and onset window highlighted; pan and zoom), an evidence table, peer comparison and verdict buttons.
T3. Create the Fix card shown after a confirmed phantom: stock correction applied, reorder suggestion with its lead-time assumption visible, recovery tracker.
T4. Add CSV export, an objective switch only if business mode is available, and the empty-slot message (for example: Only 14 items met the confidence floor today).
T5. Playwright tests: list renders at most 20; chart pans and zooms on an emulated phone; verdict updates the list.
T6. Design review: take screenshots at 1440x900 and 390x844 into reports/screens/, write a short critique against README sections 7.2 (anti-slop rules) and 7.3 (colour), and fix anything that looks templated before reporting.
T7. Run make lint typecheck test.

CONSTRAINTS: Never show a probability claim without calibration evidence.

ACCEPTANCE (every item must be true before you stop): Tests pass; screenshots and critique exist.

GATE (run each command and paste the real output): Playwright output; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(web): add today's 20, SKU chart and fix card

Ranked list, sales-vs-stock chart, evidence, verdicts, CSV export and
the fix card.
MSG
git push -u origin HEAD; }
```

### Prompt 19B — HQ queue, blind-spot map, store health

**Copy the box below into Antigravity:**

```text
PROMPT 19B — HQ queue, blind-spot map, store health

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-19B.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Insight screens for pillars P1, P3 and P5.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create the HQ queue page: systemic issues with affected-store count, duration, combined lost units, expandable store list and status (open, assigned, resolved).
T2. Create the blind-spot map: a grid of SKUs by stores coloured by days-to-detect, with the suggested cycle-count cadence and a printable list.
T3. Create the store health page: phantom-rate estimate with uncertainty, trend, cause mix, blind-spot count and the weekly digest (print view and CSV).
T4. Apply role visibility from README 3.1 (store managers cannot see the HQ queue); label every estimate as an estimate.
T5. Playwright tests per role; screenshots; Design review: take screenshots at 1440x900 and 390x844 into reports/screens/, write a short critique against README sections 7.2 (anti-slop rules) and 7.3 (colour), and fix anything that looks templated before reporting.
T6. Run make lint typecheck test.

CONSTRAINTS: Estimates are labelled estimates.

ACCEPTANCE (every item must be true before you stop): Role tests pass; screenshots exist.

GATE (run each command and paste the real output): Playwright output; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(web): add HQ queue, blind-spot map and store health

Role-aware insight screens with estimates labelled as estimates.
MSG
git push -u origin HEAD; }
```

### Prompt 20 — Verify mode (mobile first)

**Copy the box below into Antigravity:**

```text
PROMPT 20 — Verify mode (mobile first)

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-20.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: A manager can clear the list in minutes on a phone.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create web/app/(app)/verify/page.tsx: one card at a time with large buttons: Stock was wrong (phantom), Stock was fine, Misplaced, Delisted, Couldn't check; after a phantom, a one-tap reason code (receiving error, wrong shelf or mix-up, loss or damage, system glitch, other); optional counted quantity.
T2. Add a progress ring and a short undo window.
T3. Create web/lib/offlineQueue.ts: an IndexedDB queue with idempotency keys, retry and visible sync state; keep queued verdicts when the session expires and resend after login.
T4. Constraints: 360x800 minimum, touch targets at least 44 px, no hover-only controls, reduced-motion support.
T5. Playwright mobile emulation tests: complete 20 verdicts; offline simulation queues then syncs; double-tap creates no duplicates.
T6. Design review: take screenshots at 1440x900 and 390x844 into reports/screens/, write a short critique against README sections 7.2 (anti-slop rules) and 7.3 (colour), and fix anything that looks templated before reporting.
T7. Run make lint typecheck test.

CONSTRAINTS: No hover-only controls.

ACCEPTANCE (every item must be true before you stop): Tests pass on mobile emulation.

GATE (run each command and paste the real output): Playwright output; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(web): add mobile verify mode with offline queue

Card flow, reason codes, undo window and IndexedDB queue with
idempotent retries.
MSG
git push -u origin HEAD; }
```

### Prompt 21 — Impact and Model Lab

**Copy the box below into Antigravity:**

```text
PROMPT 21 — Impact and Model Lab

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-21.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Make the evidence visible and trustworthy.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create the Impact page: an arithmetic ladder (inputs, episodes, recovered revenue, margin, check cost, net), editable assumptions with instant recompute, an uncertainty band, a sensitivity chart, tags assumption or data-derived, and a measured-recovery panel that appears only after the minimum number of confirmed fixes.
T2. Create the Model Lab page: backtest versus baselines with intervals, ablation bars (including systemic demotion), per-store breakdown, and a synthetic or real badge that cannot be hidden. Show a reliability curve only when calibration data exists.
T3. Every headline number links to its source report, commit and dataset hash (from the API).
T4. Playwright tests: editing an assumption changes the net figure; badge is always visible.
T5. Design review: take screenshots at 1440x900 and 390x844 into reports/screens/, write a short critique against README sections 7.2 (anti-slop rules) and 7.3 (colour), and fix anything that looks templated before reporting.
T6. Run make lint typecheck test.

CONSTRAINTS: All numbers come from the API, none hard-coded.

ACCEPTANCE (every item must be true before you stop): Tests pass; sources linked.

GATE (run each command and paste the real output): Playwright output; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(web): add impact and model lab pages

Arithmetic ladder, uncertainty, measured-recovery panel, backtest and
ablation views with a synthetic or real badge.
MSG
git push -u origin HEAD; }
```

### Prompt 22 — Admin and data health

**Copy the box below into Antigravity:**

```text
PROMPT 22 — Admin and data health

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-22.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Operability and trust.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create admin pages: invite management (create single-use code bound to role and store with expiry, revoke, see use), access-request queue with approve or deny and scope assignment, user and store-access management, admin-issued password reset links.
T2. Upload page with mapping preview and quality report; ingest history; quarantine browser.
T3. Config versions with diff and rollback (audited); audit viewer with a verify button; job status; health.
T4. Playwright tests: a hostile upload is rejected with a readable message; a config rollback changes the next run and is audited; an invite cannot be used twice.
T5. Design review: take screenshots at 1440x900 and 390x844 into reports/screens/, write a short critique against README sections 7.2 (anti-slop rules) and 7.3 (colour), and fix anything that looks templated before reporting.
T6. Run make lint typecheck test.

CONSTRAINTS: Destructive actions need a fresh login.

ACCEPTANCE (every item must be true before you stop): Tests pass.

GATE (run each command and paste the real output): Playwright output; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(web): add admin console

Invites, approvals, users, uploads, quality reports, config versions,
audit viewer and job status.
MSG
git push -u origin HEAD; }
```

---

# LAYER 6 — Hardening

**What this layer is:** proving it works. Speed, phones, accessibility, tests and an attack pass by a "different person".

### Prompt 23 — Performance, mobile, accessibility

**Copy the box below into Antigravity:**

```text
PROMPT 23 — Performance, mobile, accessibility

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-23.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Prove speed and usability with captures, not claims.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Audit with emulated phones (CPU 4x throttle, slow 4G) using Lighthouse and Playwright traces; save captures under reports/perf/.
T2. Fix bundle size (analyse and cut), font loading, long tasks, memory leaks across route changes, instance counts per tier, scroll jank.
T3. Accessibility pass: keyboard paths, focus-visible, ARIA for custom widgets, contrast, screen-reader text for facts shown only in 3D, reduced motion.
T4. Record before and after numbers in docs/EVIDENCE.md with device and browser.
T5. Run make lint typecheck test.

CONSTRAINTS: No FPS or Lighthouse number without a capture file.

ACCEPTANCE (every item must be true before you stop): Agreed budgets pass, or every miss is listed with a reason.

GATE (run each command and paste the real output): Lighthouse report paths; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
perf(web): tune performance, mobile and accessibility

Bundle, font and scroll fixes, accessibility pass, captures stored in
reports/perf with before and after numbers.
MSG
git push -u origin HEAD; }
```

### Prompt 24 — Test completion

**Copy the box below into Antigravity:**

```text
PROMPT 24 — Test completion

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-24.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Fill every gap in the test suite.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Add engine property tests where missing; API contract tests from docs/openapi.json; security tests: an IDOR matrix across every endpoint and role, brute force, CSRF, header snapshot, upload abuse, log secret scan.
T2. Add Playwright journeys for manager, analyst and admin, and a visual smoke test with tolerance.
T3. Add a simple load test of the daily-list endpoint (a lightweight tool such as a Python script with httpx) and record the results honestly.
T4. Enforce coverage thresholds from RULES.md; print the coverage report.
T5. Run make test from a clean clone in a temporary folder.

CONSTRAINTS: No test may be weakened.

ACCEPTANCE (every item must be true before you stop): make test is green from a clean clone; coverage thresholds met.

GATE (run each command and paste the real output): make test output; coverage summary.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
test: complete engine, API, security and e2e suites

Fill coverage gaps, add IDOR matrix, upload abuse, log secret scan,
visual smoke and a basic load test.
MSG
git push -u origin HEAD; }
```

### Prompt 25 — Independent security review

**Copy the box below into Antigravity:**

```text
PROMPT 25 — Independent security review

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-25.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Attack our own work as an outsider would.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Using README section 6 and docs/THREAT_MODEL.md (create it if missing), actively try each threat against the running stack: IDOR on every route, session theft and fixation, CSRF, mass assignment, injection through filters and exports, upload bombs, rate-limit bypass, verbose errors, CORS, vulnerable dependencies, secrets in git history and in the web bundle.
T2. Write docs/SECURITY.md: an ASVS Level 1 style checklist marked pass, fail or not applicable with the evidence (test name or scan output) for each, plus residual risks.
T3. Fix every fail and add a regression test for each; rerun the checks.
T4. Run pip-audit, pnpm audit and gitleaks and store the outputs in reports/security/.

CONSTRAINTS: No pass without a test or scan output.

ACCEPTANCE (every item must be true before you stop): Checklist complete; every fail fixed or listed as residual risk.

GATE (run each command and paste the real output): Scan outputs; pytest server/tests/security.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
docs(security): add independent review and fix findings

ASVS-style checklist with evidence, fixes for failures and listed
residual risks.
MSG
git push -u origin HEAD; }
```

---

# LAYER 7 — Cloud (Phase B; only after Layers 1–6 are green)

**What this layer is:** the same product on free hosting. Browser → Vercel (Next.js, forwards `/api`) → Render (FastAPI) → Supabase (Postgres).
**After it:** a live link, with Postgres row-level security as a second isolation barrier.

### Layer 7 manual work (YOU) — do these before Prompt 26

1. **Supabase:** create an account → New project → choose a name, a strong database password (save it in a password manager) and the nearest region → wait until it is ready → open the project's *Connect* panel and copy the **connection string for the pooler** (if a connection fails, try the other string types; check Supabase docs). Do **not** use the `anon` or `service_role` keys anywhere. Note: free projects pause after a week of inactivity, have no automatic backups, and allow 500 MB.
2. **Where the string goes:** your local `.env` (for running migrations and loading data from your laptop) and later the Render dashboard. Never GitHub, never chat.
3. **Render:** New → Web Service → connect the GitHub repo → root directory `server` → free instance → environment variables from §0.3 → health check path `/healthz`. The agent supplies exact build and start commands in `docs/SETUP.md`. Free services sleep after 15 minutes and take about a minute to wake.
4. **Vercel:** import the repo → root directory `web` → set `BACKEND_URL` to the Render address → deploy.
5. **Back in Render:** set `ALLOWED_ORIGINS` to the Vercel address and `COOKIE_SECURE=true`.

### Prompt 26 — Postgres adapter and row-level security

**Copy the box below into Antigravity:**

```text
PROMPT 26 — Postgres adapter and row-level security

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-26.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Add the second isolation barrier (Phase B only; do this after the local product is green).

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create a Postgres repository adapter that passes the same repository tests as SQLite (parameterise the test fixtures over both adapters; use a local Postgres or a throwaway container if available).
T2. Add a migration enabling row-level security on every store-scoped table with policies based on a per-transaction setting for the allowed store ids; the API connects as a non-owner role that cannot bypass policies; migrations use a separate admin credential used only from the laptop or CI.
T3. Make audit_log and verdicts reject UPDATE and DELETE for the API role.
T4. Tests: the database blocks cross-store reads even when the application-level Scope check is removed (remove it in the test only).

CONSTRAINTS: Never use the Supabase anon or service_role keys; use a connection string only. No secrets in git.

ACCEPTANCE (every item must be true before you stop): Both adapters pass the same suite; RLS tests pass.

GATE (run each command and paste the real output): pytest output for both adapters.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(db): add Postgres adapter with row-level security

Same repository tests on both adapters; RLS blocks cross-store reads
at the database level.
MSG
git push -u origin HEAD; }
```

### Prompt 27 — Load data and deploy

**Copy the box below into Antigravity:**

```text
PROMPT 27 — Load data and deploy

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-27.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Put the same product on free hosting (Phase B).

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Make export-snapshot write only precomputed candidates, chart series and app state to the target database; print the measured database size against a 300 MB budget and stop if exceeded.
T2. Write docs/SETUP.md cloud section and docs/RUNBOOK.md: Render and Vercel settings, environment variables, health check path, wake-up and weekly keep-alive notes, smoke test steps (login, daily list, chart, verdict).
T3. Create scripts/smoke_test.py that runs the smoke steps against a base URL.
T4. Document a manual database export (the free plan has no automatic backups) and a tested restore into a scratch database.

CONSTRAINTS: No secrets in git.

ACCEPTANCE (every item must be true before you stop): Smoke test passes locally; size report printed; restore documented and tried.

GATE (run each command and paste the real output): Smoke test output; size report.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
chore(deploy): add cloud deployment, snapshot export and runbook

Snapshot loader with size report, smoke test, backup and restore notes.
MSG
git push -u origin HEAD; }
```

**YOU:** run the smoke test on your phone, log in weekly, and wake the API two minutes before any live demo.

### Prompt 27A — Deploy on AWS single box (Phase B1, optional)

**Copy the box below into Antigravity:**

```text
PROMPT 27A — Deploy on AWS single box (Phase B1, optional)

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-27A.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: A live link on AWS using the same Docker images, with real Postgres and row-level security, plus a backup path to S3.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md, docs/ARCHITECTURE.md).
T1. Write docs/DEPLOY_AWS.md with exact, numbered steps for a single EC2 instance of a free-plan-eligible type (check the AWS Free Tier page for the current list), Docker and Docker Compose installed, a private S3 bucket (encryption on, public access blocked), and the security group rules: only 80 and 443 open to the world; SSH only from my IP or not at all.
T2. Create compose.aws.yaml (extends compose.yaml): web, api, postgres:16 with a volume, and a reverse proxy for HTTPS. Provide TWO documented HTTPS options and clearly mark which needs a domain: (1) reverse proxy with automatic certificates on my own domain; (2) CloudFront in front of the instance for a default HTTPS address. Do not pick one silently; list the trade-offs in the doc.
T3. Create scripts/aws_backup.sh: daily Postgres dump compressed and copied to the S3 bucket, plus scripts/aws_restore.sh and a documented restore drill into a scratch database.
T4. Run the Postgres migrations including the row-level-security migration from Prompt 26 against the instance database through a separate admin credential used only for migrations; the API uses the non-owner role.
T5. Create scripts/smoke_test.py (extend it if it exists) to test login, daily list, chart and verdict against a base URL.
T6. Write a cost-safety section: create an AWS Budget alarm first, note that the credits page does not say what happens when credits end, and list every resource to delete after the event.
T7. Everything that needs my AWS account (creating the instance, bucket, keys, budget, domain) is written as numbered MANUAL steps for me; do not invent credentials or run AWS commands without them.

CONSTRAINTS: No access keys in git or in images. Prefer an instance role to long-lived keys. The database port is never public. Do not claim AWS facts you did not check; point to the official page.

ACCEPTANCE (every item must be true before you stop): docs/DEPLOY_AWS.md is complete and consistent with compose.aws.yaml; scripts pass shellcheck if available; the smoke test runs locally against the Compose stack.

GATE (run each command and paste the real output): Smoke test output against the local compose stack; a list of manual steps remaining.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
docs(aws): add single-instance AWS deployment guide and scripts

Compose override for AWS, backup and restore scripts, smoke test and
cost-safety checklist. Manual account steps documented.
MSG
git push -u origin HEAD; }
```

**YOU:** do the manual AWS steps M25–M28 first, then follow `docs/DEPLOY_AWS.md`.

---

# LAYER 8 — Demo and event day

### Prompt 28 — Demo mode, proof page, runbook

**Copy the box below into Antigravity:**

```text
PROMPT 28 — Demo mode, proof page, runbook

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-28.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Something you can demo even with no Wi-Fi.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md).
T1. Create `make demo`: one command that boots API and web with data preloaded and no internet, creating demo users with random passwords printed once.
T2. Create a guided tour route (landing, store, Today's 20, chart, verify on phone, impact, model lab, proof page).
T3. Create an admin Proof page with buttons that run and display the causality test, the cross-store block test and the audit-chain verification with real output.
T4. Create offline snapshot mode: if the API is unreachable the web app shows a bundled synthetic snapshot stored in IndexedDB, clearly labelled offline demo, synthetic.
T5. Write docs/RUNBOOK.md (start, stop, reset demo, common failures) and docs/QA.md with evidence-backed answers only.
T6. Time a cold start and record it; then repeat with the network disabled.

CONSTRAINTS: Demo data is always labelled synthetic or real.

ACCEPTANCE (every item must be true before you stop): make demo works from a clean clone; offline mode works.

GATE (run each command and paste the real output): Timed cold start notes.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(demo): add offline demo mode and proof page

One-command local demo, guided tour, live proof buttons and offline
snapshot mode.
MSG
git push -u origin HEAD; }
```

**YOU:** record a screen capture as a last-resort fallback.

### Prompt 29 — Absorb the surprise challenge (use on the day)

**Copy the box below into Antigravity (replace the bracketed text first):**

```text
PROMPT 29 — Absorb the surprise challenge

EXECUTION MODE: do ALL the steps below in order in this single run; do not stop after planning; do not wait for plan approval; do NOT run git commit or git push (the human does that); if something fails, fix and rerun; never claim what you did not run.

Read README.md and RULES.md first; they are binding. Work ONLY on this prompt. Before coding, list the files you will touch and your plan in at most 10 lines. Check library APIs in their real documentation or by running them; do not guess. Run the Gate commands and paste the real output. End with a Report: Done / Not done / Evidence / Risks / Next. Never claim what you did not run. If a default is not obvious, stop and ask; otherwise choose the documented default and record an ADR in docs/adr/.

New requirement from the organisers: `[PASTE VERBATIM]`.
1. Restate it in your own words and list ambiguities; ask me only if blocked.
2. Choose which registry it belongs to (ingest adapter / detector-feature / objective / view) per `docs/EXTENDING.md`; write the smallest design as an ADR.
3. Implement as a new module plus registration plus config flag, touching existing layers only through public interfaces.
4. Write tests first, including edge cases and a regression proof that causality, ≤20 and isolation still pass.
5. Add a UI surface only if the challenge needs one, in the existing design language.
6. Update docs and EVIDENCE.md. Keep `main` runnable at every commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat: add module for on-site challenge

Implement the new requirement through the registries with tests first
and a regression proof of core invariants.
MSG
git push -u origin HEAD; }
```

### Prompt 30 — Maintenance and repair (keep in reserve)

Each box is a separate prompt. Replace the bracketed text before pasting.

#### 30a — Bug

```text
PROMPT 30a — Bug

EXECUTION MODE: do ALL the steps below in order in this single run; do not stop after planning; do not wait for plan approval; do NOT run git commit or git push (the human does that); if something fails, fix and rerun; never claim what you did not run.

Read README.md and RULES.md first; they are binding. Work ONLY on this prompt. Before coding, list the files you will touch and your plan in at most 10 lines. Check library APIs in their real documentation or by running them; do not guess. Run the Gate commands and paste the real output. End with a Report: Done / Not done / Evidence / Risks / Next. Never claim what you did not run. If a default is not obvious, stop and ask; otherwise choose the documented default and record an ADR in docs/adr/.

`[symptom, steps, expected, actual, logs]` → reproduce with a failing test; find the root cause (≤5 lines); minimal fix; full suite green; note in RUNBOOK if operators could hit it.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
fix: <short description of the bug>

What changed, why, and the evidence (test or command output).
MSG
git push -u origin HEAD; }
```

#### 30b — Performance regression

```text
PROMPT 30b — Performance regression

EXECUTION MODE: do ALL the steps below in order in this single run; do not stop after planning; do not wait for plan approval; do NOT run git commit or git push (the human does that); if something fails, fix and rerun; never claim what you did not run.

Read README.md and RULES.md first; they are binding. Work ONLY on this prompt. Before coding, list the files you will touch and your plan in at most 10 lines. Check library APIs in their real documentation or by running them; do not guess. Run the Gate commands and paste the real output. End with a Report: Done / Not done / Evidence / Risks / Next. Never claim what you did not run. If a default is not obvious, stop and ask; otherwise choose the documented default and record an ADR in docs/adr/.

metric `[FPS / LCP / p95 latency / job time]` went `[X]`→`[Y]` → capture a profile, name the top three causes with evidence, fix in order of impact, re-measure the same way, record before/after.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
perf: <metric> back to <target>

What changed, why, and the evidence (test or command output).
MSG
git push -u origin HEAD; }
```

#### 30c — Dependency upgrade

```text
PROMPT 30c — Dependency upgrade

EXECUTION MODE: do ALL the steps below in order in this single run; do not stop after planning; do not wait for plan approval; do NOT run git commit or git push (the human does that); if something fails, fix and rerun; never claim what you did not run.

Read README.md and RULES.md first; they are binding. Work ONLY on this prompt. Before coding, list the files you will touch and your plan in at most 10 lines. Check library APIs in their real documentation or by running them; do not guess. Run the Gate commands and paste the real output. End with a Report: Done / Not done / Evidence / Risks / Next. Never claim what you did not run. If a default is not obvious, stop and ask; otherwise choose the documented default and record an ADR in docs/adr/.

`[package]`→`[version]` → read the changelog, list breaking changes, upgrade alone in one commit, run all gates and audits, fix breakage without weakening tests.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
chore(deps): upgrade <package> to <version>

What changed, why, and the evidence (test or command output).
MSG
git push -u origin HEAD; }
```

#### 30d — Security incident

```text
PROMPT 30d — Security incident

EXECUTION MODE: do ALL the steps below in order in this single run; do not stop after planning; do not wait for plan approval; do NOT run git commit or git push (the human does that); if something fails, fix and rerun; never claim what you did not run.

Read README.md and RULES.md first; they are binding. Work ONLY on this prompt. Before coding, list the files you will touch and your plan in at most 10 lines. Check library APIs in their real documentation or by running them; do not guess. Run the Gate commands and paste the real output. End with a Report: Done / Not done / Evidence / Risks / Next. Never claim what you did not run. If a default is not obvious, stop and ask; otherwise choose the documented default and record an ADR in docs/adr/.

`[description]` → contain (rotate secrets, revoke sessions, disable the route), preserve logs and the audit chain, scope the impact from the audit log, write a timeline, fix the root cause with a regression test, document in `docs/SECURITY.md`. Never delete logs.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
fix(security): <incident summary>

What changed, why, and the evidence (test or command output).
MSG
git push -u origin HEAD; }
```

#### 30e — Data problem

```text
PROMPT 30e — Data problem

EXECUTION MODE: do ALL the steps below in order in this single run; do not stop after planning; do not wait for plan approval; do NOT run git commit or git push (the human does that); if something fails, fix and rerun; never claim what you did not run.

Read README.md and RULES.md first; they are binding. Work ONLY on this prompt. Before coding, list the files you will touch and your plan in at most 10 lines. Check library APIs in their real documentation or by running them; do not guess. Run the Gate commands and paste the real output. End with a Report: Done / Not done / Evidence / Risks / Next. Never claim what you did not run. If a default is not obvious, stop and ask; otherwise choose the documented default and record an ADR in docs/adr/.

`[symptom]` → read the quality report and quarantine, compare with the contract, decide whether data or code is wrong, fix, re-run idempotently. Never hand-edit canonical data.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
fix(data): <ingest problem summary>

What changed, why, and the evidence (test or command output).
MSG
git push -u origin HEAD; }
```

#### 30f — Score drift

```text
PROMPT 30f — Score drift

EXECUTION MODE: do ALL the steps below in order in this single run; do not stop after planning; do not wait for plan approval; do NOT run git commit or git push (the human does that); if something fails, fix and rerun; never claim what you did not run.

Read README.md and RULES.md first; they are binding. Work ONLY on this prompt. Before coding, list the files you will touch and your plan in at most 10 lines. Check library APIs in their real documentation or by running them; do not guess. Run the Gate commands and paste the real output. End with a Report: Done / Not done / Evidence / Risks / Next. Never claim what you did not run. If a default is not obvious, stop and ask; otherwise choose the documented default and record an ADR in docs/adr/.

verified precision of listed items fell `[X]`→`[Y]` → check data shifts (promotions, range changes), propose changes only through the backtest harness, do not tune on the latest window.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
fix(engine): <drift cause>

What changed, why, and the evidence (test or command output).
MSG
git push -u origin HEAD; }
```

#### 30g — Rollback

```text
PROMPT 30g — Rollback

EXECUTION MODE: do ALL the steps below in order in this single run; do not stop after planning; do not wait for plan approval; do NOT run git commit or git push (the human does that); if something fails, fix and rerun; never claim what you did not run.

Read README.md and RULES.md first; they are binding. Work ONLY on this prompt. Before coding, list the files you will touch and your plan in at most 10 lines. Check library APIs in their real documentation or by running them; do not guess. Run the Gate commands and paste the real output. End with a Report: Done / Not done / Evidence / Risks / Next. Never claim what you did not run. If a default is not obvious, stop and ask; otherwise choose the documented default and record an ADR in docs/adr/.

to release `[tag]` → revert the app, run the documented migration downgrade if safe, verify health and smoke tests, record in the audit log and RUNBOOK.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
revert: roll back to <tag>

What changed, why, and the evidence (test or command output).
MSG
git push -u origin HEAD; }
```

#### 30h — New feature

```text
PROMPT 30h — New feature

EXECUTION MODE: do ALL the steps below in order in this single run; do not stop after planning; do not wait for plan approval; do NOT run git commit or git push (the human does that); if something fails, fix and rerun; never claim what you did not run.

Read README.md and RULES.md first; they are binding. Work ONLY on this prompt. Before coding, list the files you will touch and your plan in at most 10 lines. Check library APIs in their real documentation or by running them; do not guess. Run the Gate commands and paste the real output. End with a Report: Done / Not done / Evidence / Risks / Next. Never claim what you did not run. If a default is not obvious, stop and ask; otherwise choose the documented default and record an ADR in docs/adr/.

`[feature]` → place it via `docs/EXTENDING.md`, ADR, tests first, implement, document, confirm invariants still pass.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat: <feature>

What changed, why, and the evidence (test or command output).
MSG
git push -u origin HEAD; }
```

### Prompt 31 — Final truth audit (run last, as a skeptic)

**Copy the box below into a NEW Antigravity session:**

```text
PROMPT 31 — Final truth audit

EXECUTION MODE: do ALL the steps below in order in this single run; do not stop after planning; do not wait for plan approval; do NOT run git commit or git push (the human does that); if something fails, fix and rerun; never claim what you did not run.

Read README.md and RULES.md first; they are binding.

You are an independent auditor, not the author.
1. Extract every factual claim from README, docs, UI copy and comments (metrics, "secure", "fast", "tested", "supports X").
2. For each, find the command or test that supports it and re-run it now. Table: claim / evidence / re-run result / verdict (supported, unsupported, contradicted).
3. Remove or reword every unsupported or contradicted claim, or mark it [Target].
4. Confirm synthetic results are labelled synthetic everywhere including the UI; confirm the score is not called a probability unless calibration evidence exists.
5. Confirm no secrets in git history or the web bundle (scan), no real dataset in git, lockfiles committed.
6. Clone the repo fresh into an empty folder and follow the README exactly; list every failed step.
7. Produce the final `docs/EVIDENCE.md` and a ten-line honest summary: complete, partial, missing.
Do not change features in this pass except claim wording and broken setup steps.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
docs: apply final claim audit

Reword or remove unsupported claims, finalise EVIDENCE.md and the
fresh-clone setup steps.
MSG
git push -u origin HEAD; }
```

---

# LAYER 9 — Stretch (Phase C)

Only after Layer 8. Each box is a separate prompt.

#### S1 — Learned demand model (gated experiment)

```text
PROMPT S1 — Learned demand model (gated experiment)

Read README.md and RULES.md first; they are binding. Never claim what you did not run.

EXECUTION MODE (read carefully):
- This prompt is ONE batch of tasks. Create a task list from TASKS below and execute ALL of them, in order, in this single run. Do not stop after planning, after writing documentation, or after the first task.
- Do not wait for approval of your plan. Write a plan of at most 15 lines to docs/plans/PROMPT-S1.md and carry on. Stop only if you are blocked by a missing input or a decision that changes the design; then state exactly what you need.
- Task 0 is always: list the existing files and read those related to this prompt. Extend existing files. Never recreate or overwrite work from earlier prompts. Never create files that belong to later prompts.
- Write real code and real tests; documents alone do not complete this prompt.
- Do NOT run git commit or git push. The human does that.
- If a command fails, fix the cause and rerun until it passes. Never skip, weaken or delete a test to get green.

GOAL: Test whether a learned demand model improves the statistical one. Keep it only if the backtest proves it.

TASKS (execute all, in order):
T0. List existing files and read those related to this prompt (and README.md, RULES.md, docs/ARCHITECTURE.md).
T1. Create server/cli/train_demand.py: build features from past data only (SKU-store recent rates, weekday, promotion flag, store format, trend, lagged sales), train a LightGBM model with a Poisson-type objective on a rolling past window, exclude suspicious stretches and stock-out days, validate with rolling-origin time splits (never random splits).
T2. Save the model under models/ with a version file containing the dataset hash, commit hash, parameters and validation metrics.
T3. Add a pluggable demand backend in server/engine/demand.py (statistical or learned) selected by config; the learned one loads the saved model; fall back to statistical if the model file is missing or the gate says OFF.
T4. Create the gate: run the backtest with both backends on earlier windows and write reports/ml_gate.json; the learned model is ON only if it improves precision@20 beyond the bootstrap interval. Otherwise the gate says OFF and the report says tried, no gain.
T5. Tests: no row from day t or later is used when predicting day t (perturbation test); the model file version must match the dataset hash or the engine refuses to load it; the gate is honoured.
T6. Run make backtest with both backends and make lint typecheck test.

CONSTRAINTS: Never train on or look at the organisers hidden evaluation labels. Training happens only in the CLI, never inside the API. No GPU or cloud training service.

ACCEPTANCE (every item must be true before you stop): Gate report exists with a clear ON or OFF verdict and numbers; tests pass.

GATE (run each command and paste the real output): reports/ml_gate.json; make backtest output; make lint typecheck test.

FINISH: print (a) files created, (b) files changed, (c) the gate output, (d) the Report: Done / Not done / Evidence / Risks / Next. Then stop. Do not commit.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(ml): add gated learned demand model

What changed, why, and the evidence (test or command output).
MSG
git push -u origin HEAD; }
```

#### S2 — Admin two-factor (TOTP)

```text
PROMPT S2 — Admin two-factor (TOTP)

EXECUTION MODE: do ALL the steps below in order in this single run; do not stop after planning; do not wait for plan approval; do NOT run git commit or git push (the human does that); if something fails, fix and rerun; never claim what you did not run.

Read README.md and RULES.md first; they are binding. Work ONLY on this prompt. Before coding, list the files you will touch and your plan in at most 10 lines. Check library APIs in their real documentation or by running them; do not guess. Run the Gate commands and paste the real output. End with a Report: Done / Not done / Evidence / Risks / Next. Never claim what you did not run. If a default is not obvious, stop and ask; otherwise choose the documented default and record an ADR in docs/adr/.

Implement: Admin two-factor (TOTP).
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(security): add admin TOTP

What changed, why, and the evidence (test or command output).
MSG
git push -u origin HEAD; }
```

#### S3 — Shared rate limits and cache (Redis)

```text
PROMPT S3 — Shared rate limits and cache (Redis)

EXECUTION MODE: do ALL the steps below in order in this single run; do not stop after planning; do not wait for plan approval; do NOT run git commit or git push (the human does that); if something fails, fix and rerun; never claim what you did not run.

Read README.md and RULES.md first; they are binding. Work ONLY on this prompt. Before coding, list the files you will touch and your plan in at most 10 lines. Check library APIs in their real documentation or by running them; do not guess. Run the Gate commands and paste the real output. End with a Report: Done / Not done / Evidence / Risks / Next. Never claim what you did not run. If a default is not obvious, stop and ask; otherwise choose the documented default and record an ADR in docs/adr/.

Implement: Shared rate limits and cache (Redis). if more than one API instance is ever used.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(security): add shared rate limiting

What changed, why, and the evidence (test or command output).
MSG
git push -u origin HEAD; }
```

#### S4 — Metrics and dashboards

```text
PROMPT S4 — Metrics and dashboards

EXECUTION MODE: do ALL the steps below in order in this single run; do not stop after planning; do not wait for plan approval; do NOT run git commit or git push (the human does that); if something fails, fix and rerun; never claim what you did not run.

Read README.md and RULES.md first; they are binding. Work ONLY on this prompt. Before coding, list the files you will touch and your plan in at most 10 lines. Check library APIs in their real documentation or by running them; do not guess. Run the Gate commands and paste the real output. End with a Report: Done / Not done / Evidence / Risks / Next. Never claim what you did not run. If a default is not obvious, stop and ask; otherwise choose the documented default and record an ADR in docs/adr/.

Implement: Metrics and dashboards.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
feat(obs): add metrics and dashboards

What changed, why, and the evidence (test or command output).
MSG
git push -u origin HEAD; }
```

#### S5 — Load testing and container scanning

```text
PROMPT S5 — Load testing and container scanning

EXECUTION MODE: do ALL the steps below in order in this single run; do not stop after planning; do not wait for plan approval; do NOT run git commit or git push (the human does that); if something fails, fix and rerun; never claim what you did not run.

Read README.md and RULES.md first; they are binding. Work ONLY on this prompt. Before coding, list the files you will touch and your plan in at most 10 lines. Check library APIs in their real documentation or by running them; do not guess. Run the Gate commands and paste the real output. End with a Report: Done / Not done / Evidence / Risks / Next. Never claim what you did not run. If a default is not obvious, stop and ask; otherwise choose the documented default and record an ADR in docs/adr/.

Implement: Load testing and container scanning.
```

**After the Gate is green, paste this into your terminal (it refuses to commit if a secret or raw-data file is staged, then commits and pushes):**

```bash
git status --short
git add -A
git diff --cached --name-only | grep -E '(^|/)\.env$|^data/raw/|\.(db|sqlite3?)$' && echo "STOP: a secret or data file is staged. Run: git reset" || { git commit -F - <<'MSG'
test: add load tests and container scan

What changed, why, and the evidence (test or command output).
MSG
git push -u origin HEAD; }
```


---

## Appendix A — Priorities and timeline

**Non-negotiable (cut everything else first):** Layer 3 engine with the invariant tests; Layer 4 security core, invite sign-up and store-isolation tests; Login/Sign-up and the landing page (Prompts 15B, 17) with a working `static` fallback; Today's 20 with the sales-vs-stock chart; pillars P1 (systemic routing) and P4 (fix closure) in a basic form; honest README and EVIDENCE.

**First to trim:** Store health digest (7D part 2), Admin polish (22), Model Lab details (21), blind-spot map visuals (19B), Layer 7 cloud, Layer 9.

| When | Do |
|---|---|
| Thu 17 Dec (today) | Layer 0, Prompts 0–4, **4B walking skeleton**, then Prompts 5–6 (engine core and causality tests). Frontend owner starts Prompts 15 and 16 in parallel |
| Fri 18 Dec, hour 0–3 | Put real data in; repeat Prompts 2 and 4; make `make submit` and `evaluate.py` run on real data; first real backtest |
| Fri 18 Dec, hour 3–10 | Prompt 29 (surprise challenge) first; Prompts 7–13 (insights, security, API); 15B, 17, 19 |
| Fri 18 Dec, night | Prompts 18, 20, 21–25 as time allows |
| Sat 19 Dec, morning | Prompt 28 demo mode, Prompt 31 audit, rehearsal; Layer 7 cloud only if everything above is green |

These estimates are guesses, not measurements. Re-plan after each gate.

## Appendix B — Working with Antigravity

- One prompt per task; paste the Preamble each time.
- Reject any plan that changes the stack in README §5.1.
- Ask for command output, not summaries; run the Gate yourself.
- Commit after each green gate.
- If an agent invents a library function that does not exist, tell it to read the library's real docs or run it before continuing.

## Appendix C — Honest limits

- Real data and the organisers' scorer have not been seen by the author of this plan; synthetic numbers do not predict real scores.
- The score may never be calibratable without labels.
- 3D smoothness on your specific phone is unknown until measured.
- Free-tier facts were checked on 2026-12-16 and can change.
- Antigravity's exact settings and behaviour were not verified here.

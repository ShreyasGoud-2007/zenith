# Phantom Radar — Environment & Setup Guide

> **Status:** Initialized at **Prompt 0 (Environment check)**. Commands marked `[Pending Prompt X]` will be added as those layers are built.

---

## 1. Required Tools and Versions

Per `README.md` §5.1 and `PROMPT.md` §0.1, the following tools are required for **Phase A (local core)** and **CI/quality gates**:

| Tool | Required Version / Role | Check Command | Status on This Machine (2026-12-17) |
|---|---|---|---|
| **Git** | Any recent Git 2.x (version control) | `git --version` | Installed: `git version 2.54.0.windows.1` |
| **Node.js** | Current LTS (22.x or 24.x) | `node --version` | Installed: `v24.19.0` |
| **Corepack** | Bundled with Node.js (manages `pnpm`) | `corepack --version` | Installed: `0.35.0` |
| **pnpm** | Pinned via `corepack enable` (web app package manager) | `pnpm --version` | **MISSING** (`pnpm` not found on PATH; `corepack enable` not yet run) |
| **Python** | 3.12 or newer (server & detection engine) | `python --version` | Installed: `Python 3.13.7` |
| **uv** | Latest stable (Python env & lockfile manager) | `uv --version` | Installed: `uv 0.11.28 (ebf0f43d7 2026-07-07 x86_64-pc-windows-msvc)` |
| **Chromium browser** | Any modern Chromium (Playwright & 3D checks) | Check Chrome / Edge version | Installed: Google Chrome `159.0.8154.60`, Microsoft Edge `159.0.4402.55` |
| **GNU Make** | Required for `Makefile` targets (`make setup`, `make test`, etc.) | `make --version` | **MISSING** on Windows host PowerShell |
| **gitleaks** | Secret scanning (pre-commit hook & CI per `RULES.md` §48) | `gitleaks version` | **MISSING** on Windows host PATH |
| **actionlint** | GitHub Actions workflow linter (`RULES.md` §56) | `actionlint -version` | **MISSING** on Windows host PATH |
| **pre-commit** | Local Git hook runner (`PROMPT.md` Prompt 1 T8) | `pre-commit --version` | **MISSING** on Windows host PATH |
| **WSL2** *(Windows only)* | Recommended Linux-like shell (`PROMPT.md` §0.1) | `wsl --status` | **UNKNOWN** in sandbox (`Wsl/E_ACCESSDENIED`; verify in your own PowerShell) |
| **Docker Desktop** | Optional (`PROMPT.md` §0.1); not required to run | `docker --version` | Installed: `Docker version 29.6.2, build dfc4efb` |
| **Gemini Antigravity** | Coding agent IDE | — | Running |

### How to check all tools (PowerShell)

```powershell
git --version
node --version
corepack --version
pnpm --version
python --version
uv --version
make --version
gitleaks version
actionlint -version
pre-commit --version
docker --version
wsl --status
```

### How to fix the missing tools (manual or with your approval)

1. **Enable `pnpm` via Corepack** (run in an elevated PowerShell if symlink creation requires admin, or install `pnpm` directly):
   ```powershell
   corepack enable
   pnpm --version
   ```
2. **GNU `make` & Linux-like shell (Windows):**
   - **Recommended (`PROMPT.md` §0.1):** Use **WSL2** (Ubuntu) and keep the repo inside the WSL2 filesystem, with `make`, `git`, `python3.12+`, `uv`, `node`, `pnpm`, and `gitleaks` installed inside WSL2.
   - **Native Windows alternative:** Install GNU Make via winget (`winget install ezwinports.make` or `GnuWin32.Make`) or Chocolatey (`choco install make`).
3. **`gitleaks` & `actionlint`:**
   - Install via winget (`winget install Gitleaks.Gitleaks` / `winget install rhysd.actionlint`) or inside WSL2 (`apt` / GitHub release binary).
4. **`pre-commit`:**
   - Install once Python tooling is ready via `uv tool install pre-commit` (or inside `server/` dev dependencies / WSL2) before running Prompt 1 T8.

---

## 2. Environment Variables (`.env`)

In **Prompt 1**, `.env.example` will be created with placeholder values. Copy `.env.example` to `.env` (never commit `.env`, never paste real values into chat or logs).

Table from `PROMPT.md` §0.3:

| Name | Phase | What it is | Where it comes from | Secret? |
|---|---|---|---|---|
| `APP_ENV` | A, B | `development` or `production` | You type | No |
| `DATABASE_URL` | A, B | A: a local SQLite path (default is fine). B: Supabase Postgres connection string | A: leave default. B: Supabase dashboard (*Connect* → pooler string) | **Yes** in B |
| `SESSION_SECRET` | A, B | Random value used to sign CSRF tokens | Generate 32+ random bytes (see §3 below) | **Yes** |
| `DATA_DIR` | A, B | Folder holding Parquet files | Default is fine | No |
| `ALLOWED_ORIGINS` | A, B | Exact web addresses allowed to call the API | A: `http://localhost:3000`. B: your Vercel address | No |
| `COOKIE_SECURE` | A, B | `false` locally (HTTP), `true` over HTTPS (Phase B) | You set | No |
| `BACKEND_URL` | Web, A, B | Where Next.js forwards `/api` calls | A: `http://localhost:8000`. B: your Render address | No |
| First admin password | A, B | Typed at an interactive prompt when running `create-admin` | You choose a long passphrase | **Yes** (never stored in a file) |

### Transitioning Phase A → Phase B (Cloud)

Do **not** edit code to switch environments. Set `DATABASE_URL`, `ALLOWED_ORIGINS`, `COOKIE_SECURE`, and `BACKEND_URL` in the Render and Vercel dashboards. Rotate `SESSION_SECRET` in the host dashboard (this invalidates existing sessions, which is expected). Never use Supabase `anon` or `service_role` keys anywhere.

---

## 3. Generating a Random `SESSION_SECRET`

Run this exact Python command (cross-platform: works on Windows PowerShell, WSL2, macOS, and Linux) to generate a 256-bit (32-byte) URL-safe random secret:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(32))"
```

Paste the printed string into your local `.env` file as `SESSION_SECRET=<value>`. Never print `.env` or paste the generated secret into chat.

*(Equivalent on WSL2/Linux/macOS with OpenSSL: `openssl rand -base64 32` or `openssl rand -hex 32`.)*

---

## 4. Creating the First Admin

Per `README.md` §3.1, §6.2 and `PROMPT.md` §0.3, M10, Prompt 11:

- **No open sign-up and no default admin credentials.** Nobody can choose their own role or store during sign-up; non-admin users join only via an admin-generated single-use invite code or an admin-approved access request.
- The first `admin` account is created locally via the `create-admin` CLI command under `server/cli/` (**[Pending Prompt 11 — Security core]**).
- When running `create-admin`:
  1. Ensure `.env` is configured (`DATABASE_URL`, `SESSION_SECRET`, etc.) and migrations are applied (`make migrate` — `[Pending Prompt 1 / Prompt 3]`).
  2. Run `uv run python -m server.cli create-admin` from `server/` (`[Pending Prompt 11]`, per `PROMPT.md` Prompt 11 T4).
  3. Enter the admin email/username and type a **long passphrase** interactively at the terminal prompt (never pass the password on the command line or store it in `.env`).
  4. Save the passphrase in your password manager.

---

## 5. Runbook Targets (Planned)

Defined in `README.md` §10 and `PROMPT.md` Prompt 1 (`Makefile` targets not created yet; planned for Prompt 1 onward):

- `make setup` — install `server/` (`uv`) and `web/` (`pnpm`) dependencies
- `make seed-synthetic` — generate synthetic dataset & seed local SQLite DB (`[Pending Prompt 4]`)
- `make dev` — start API (`:8000`) and web (`:3000`) (`[Pending Prompt 1 / 4B]`)
- `make test` / `make lint` / `make typecheck` — run quality gates (`[Pending Prompt 1]`)
- `make submit` — produce ranked submission file (`[Pending Prompt 4B]`)
- `make backtest` — run rolling-origin backtest & write `reports/` (`[Pending Prompt 9]`)


---

## 6. Pre-commit Hooks

`.pre-commit-config.yaml` runs `ruff`, `ruff-format`, `gitleaks`, `actionlint`, and `prettier` locally before each commit.

Install and verify hooks once `pre-commit` is available:

```bash
pre-commit install
pre-commit run --all-files
```

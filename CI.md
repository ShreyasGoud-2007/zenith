# Phantom Radar: Continuous integration contract

> **Status (v4).** Specification plus a **reference workflow** that Prompt 1 turns into `.github/workflows/ci.yml`. The reference was linted and its parts were tested on 2026-12-17 (see §8). It has **not been run on GitHub**: nothing here may be called "green" until the human sees `ci-green` succeed on a real push.

## 1. What "green" means

- **Green** = the required check **`ci-green`** succeeded on GitHub for the exact commit. Nothing else counts: not "it passed on my laptop", not an agent's report.
- The agent cannot push or read GitHub. Every agent report therefore ends with `CI on GitHub: unverified`. The human closes that gap (§7).
- `ci-green` is an aggregate job. It fails if any required job failed, was cancelled **or was skipped**, so a skipped job can never pass silently.

## 2. Jobs and the Makefile contract

CI only calls `make` targets, so the laptop and CI run the same commands (RULES G2).

| Job (id) | Runs | Needs | Added by |
|---|---|---|---|
| `server` | `make setup-server lint-server typecheck-server test-server` | none | Prompt 1 |
| `web` | `make setup-web lint-web typecheck-web test-web` | none | Prompt 1 |
| `e2e` | `make setup`, Chromium install, `make e2e` (Playwright against the production build and the API on sample data) | none | Prompt 1 (trivial test), grows with Prompts 4B, 15 onward |
| `audit` | `make setup`, `make audit` | none | Prompt 1 |
| `secrets` | gitleaks over the full git history | none | Prompt 1 |
| `ci-green` | verifies every job above (and every later required job) succeeded | all required jobs | Prompt 1 |
| `docker` | build both images, start Compose, smoke-test `/healthz` | none | Prompt 14B |
| `postgres` | repository and row-level-security tests against a `postgres:16` service container | none | Prompt 26 |
| `report-lighthouse` | Lighthouse on the production build, **report only** (uploads the report, never blocks) | not in `ci-green` | Prompt 23 |
| `redis`, `report-trivy` | only if Phase C Prompts S3 / S5 are built | as stated in those prompts | S3, S5 |

Makefile targets that must exist after Prompt 1 (each exits non-zero on failure):

| Target | Meaning |
|---|---|
| `setup`, `setup-server`, `setup-web` | `uv sync --locked` in `server/`; `pnpm install --frozen-lockfile` in `web/` |
| `lint-server` | `ruff check`, `ruff format --check`, `lint-imports`, and `python ../scripts/check_ci.py` |
| `lint-web` | ESLint, Prettier check (and `pnpm contrast` from Prompt 15) |
| `typecheck-server`, `typecheck-web` | `mypy --strict`; `tsc --noEmit` |
| `test-server`, `test-web` | `pytest`; `vitest run` |
| `e2e` | Playwright (starts API and web through its `webServer` config) |
| `audit` | `audit-server` (pip-audit on the locked versions) and `audit-web` (`pnpm audit --audit-level high --prod`), exceptions only via `docs/security/audit-exceptions.md` |
| `lint`, `typecheck`, `test` | server + web versions of each |
| **`ci`** | `lint typecheck test audit` (fast, no browser). Backend prompts run this |
| **`ci-full`** | `ci` + `e2e`. Frontend prompts and every later prompt run this |

## 3. Reference workflow (Prompt 1 implements this, changing only what the repository layout forces)

All action references are full commit SHAs. The tags in the comments were resolved with `git ls-remote` on 2026-12-17 and are the latest stable tags then. Dependabot keeps them fresh; do not edit pins by hand.

```yaml
name: ci

on:
  push:
    branches: [main]
  pull_request:

permissions:
  contents: read

concurrency:
  group: ci-${{ github.ref }}
  cancel-in-progress: true

jobs:
  server:
    name: server (lint, types, tests)
    runs-on: ubuntu-24.04
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951 # v10.4.2
        with:
          python-version: "3.12"
          enable-cache: true
          cache-dependency-glob: server/uv.lock
      - run: make setup-server
      - run: make lint-server
      - run: make typecheck-server
      - run: make test-server

  web:
    name: web (lint, types, unit tests)
    runs-on: ubuntu-24.04
    timeout-minutes: 20
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: pnpm/action-setup@73e46992e05b19abd31f2f3c20e0e7370d762115 # v6.1.1
        with:
          package_json_file: web/package.json
      - uses: actions/setup-node@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce # v7.2.0
        with:
          node-version-file: web/.nvmrc
          cache: pnpm
          cache-dependency-path: web/pnpm-lock.yaml
      - run: make setup-web
      - run: make lint-web
      - run: make typecheck-web
      - run: make test-web

  e2e:
    name: e2e (Playwright, Chromium)
    runs-on: ubuntu-24.04
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951 # v10.4.2
        with:
          python-version: "3.12"
          enable-cache: true
          cache-dependency-glob: server/uv.lock
      - uses: pnpm/action-setup@73e46992e05b19abd31f2f3c20e0e7370d762115 # v6.1.1
        with:
          package_json_file: web/package.json
      - uses: actions/setup-node@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce # v7.2.0
        with:
          node-version-file: web/.nvmrc
          cache: pnpm
          cache-dependency-path: web/pnpm-lock.yaml
      - run: make setup
      - name: Install Chromium and its system libraries
        working-directory: web
        run: pnpm exec playwright install --with-deps chromium
      - run: make e2e
      - name: Keep the Playwright report when the run fails
        if: failure()
        uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7.0.2
        with:
          name: playwright-report
          path: |
            web/playwright-report
            web/test-results
          if-no-files-found: ignore
          retention-days: 7

  audit:
    name: dependency audit
    runs-on: ubuntu-24.04
    timeout-minutes: 15
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          persist-credentials: false
      - uses: astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951 # v10.4.2
        with:
          python-version: "3.12"
          enable-cache: true
          cache-dependency-glob: server/uv.lock
      - uses: pnpm/action-setup@73e46992e05b19abd31f2f3c20e0e7370d762115 # v6.1.1
        with:
          package_json_file: web/package.json
      - uses: actions/setup-node@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce # v7.2.0
        with:
          node-version-file: web/.nvmrc
          cache: pnpm
          cache-dependency-path: web/pnpm-lock.yaml
      - run: make setup
      - run: make audit

  secrets:
    name: secret scan (gitleaks)
    runs-on: ubuntu-24.04
    timeout-minutes: 10
    env:
      GITLEAKS_VERSION: "8.30.1"
      GITLEAKS_SHA256: "551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb"
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
        with:
          fetch-depth: 0
          persist-credentials: false
      - name: Install gitleaks (pinned version, checksum verified)
        run: |
          set -euo pipefail
          curl -sSfL -o gitleaks.tgz "https://github.com/gitleaks/gitleaks/releases/download/v${GITLEAKS_VERSION}/gitleaks_${GITLEAKS_VERSION}_linux_x64.tar.gz"
          echo "${GITLEAKS_SHA256}  gitleaks.tgz" | sha256sum -c -
          tar -xzf gitleaks.tgz gitleaks
      - name: Scan the full git history
        run: ./gitleaks git --redact --no-banner .

  ci-green:
    name: ci-green
    if: always()
    needs: [server, web, e2e, audit, secrets]
    runs-on: ubuntu-24.04
    timeout-minutes: 5
    steps:
      - name: Every required job must have succeeded
        env:
          RESULTS: ${{ join(needs.*.result, ' ') }}
        run: |
          set -eu
          echo "job results: ${RESULTS}"
          for r in ${RESULTS}; do
            if [ "${r}" != "success" ]; then
              echo "A required job did not succeed (skipped and cancelled count as failures)."
              exit 1
            fi
          done
```

Notes on choices:

- **gitleaks** runs as the MIT-licensed binary, version-pinned and checksum-verified, because the `gitleaks-action` wrapper ships under a commercial end-user licence (organisation repositories need a licence key).
- **Python 3.12** in CI is the declared minimum in `pyproject.toml`; local machines may run a newer Python (the 2026-12-17 machine snapshot reports 3.13). A bug that exists only on one of them shows up as a red CI run, which is the point.
- **Node** comes from `web/.nvmrc`; **pnpm** comes from the `packageManager` field in `web/package.json`. Prompt 1 creates both so local and CI cannot drift.
- `concurrency` cancels older runs of the same ref; the older run then shows as cancelled, which is expected.

## 4. Per-prompt CI obligations

Every prompt's EXECUTION MODE contains the CI-parity rule: if the prompt adds a check, command, dependency or build step, it adds the Makefile target, the CI job (and its name in the `ci-green` needs list), the row in §2, and keeps `python scripts/check_ci.py` passing, in the same run. The prompt's ACCEPTANCE requires `make ci` (backend prompts) or `make ci-full` (frontend and later prompts) to pass with the real output pasted.

`scripts/check_ci.py` (written in Prompt 1, with tests) fails when any of these is true:

1. A workflow file is not valid YAML.
2. A `uses:` reference (other than a local `./` path) is not a 40-hex commit SHA with a trailing version comment.
3. There is no top-level `permissions:`, or a job asks for write access that is not in an allow-list file.
4. A job has no `timeout-minutes`.
5. `continue-on-error: true`, `|| true`, `if: false` or `pull_request_target` appears anywhere.
6. A `make <target>` used in a `run:` step does not exist in the Makefile.
7. `ci-green` is missing, lacks `if: always()`, or its `needs` does not include every job whose id does not start with `report-`.
8. A job id is missing from the table in §2.

## 5. Repository settings the human does (the agent cannot)

| Step | Where | Why |
|---|---|---|
| Turn on Dependabot alerts and version updates | GitHub repository settings (exact menu names not verified) | Keeps action pins and dependencies current. `.github/dependabot.yml` is written in Prompt 1 |
| Make `ci-green` a required status check on `main` | Branch protection or rulesets (may be unavailable on a free **private** repository; not verified) | A red commit then cannot be merged. If unavailable: the rule is "never demo or merge a commit whose `ci-green` is not green" |
| Install the pre-commit hooks | `pre-commit install` (Prompt 1 documents it) | Catches secrets and workflow mistakes before they reach GitHub |

Pre-commit entries for the two checks that protect `.github/` and secrets (hook ids and tags confirmed on 2026-12-17):

```yaml
repos:
  - repo: https://github.com/rhysd/actionlint
    rev: v1.7.12
    hooks:
      - id: actionlint
  - repo: https://github.com/gitleaks/gitleaks
    rev: v8.30.1
    hooks:
      - id: gitleaks
```

## 6. Why CI goes red, and the fix (check here before asking for help)

| Symptom | Usual cause | Fix |
|---|---|---|
| `make: command not found` locally, fine in CI | Windows shell without GNU make | Use WSL2 or install make (`docs/SETUP.md` §1). Never edit CI to match a broken laptop |
| `uv sync --locked` fails | `pyproject.toml` changed without `uv lock` | Run `uv lock`, commit `uv.lock` |
| `pnpm install --frozen-lockfile` fails | `package.json` changed without updating the lockfile | Run `pnpm install`, commit `pnpm-lock.yaml` |
| pnpm not found or wrong version | `packageManager` missing from `web/package.json` | Add it (Prompt 1 T5) |
| Playwright: "browser not found" or missing system libraries | Chromium install step skipped | Keep the `playwright install --with-deps chromium` step |
| e2e passes locally, fails in CI | Different Node/Python, port clash, or data not seeded | Compare versions (§3 notes), read the uploaded `playwright-report` artifact |
| Audit job red with no code change | A new advisory was published | Upgrade the dependency; if no fix exists, add a dated entry to `docs/security/audit-exceptions.md` |
| Audit job red with a network or endpoint error, not a finding | Registry or advisory service problem | Re-run once. If it persists, record it in an ADR and ask; never add `|| true` |
| gitleaks red | A real secret, or a test fixture that looks like one | Rotate a real secret (it is already in history) and scrub; for a fixture, make it clearly fake and add a narrow allowlist entry with a comment |
| `ci-green` red, every other job green | A job was skipped or cancelled | Re-run the cancelled job; find why one was skipped |
| `check_ci.py` fails | Unpinned action, missing timeout, missing target | Fix the workflow, not the checker |
| Docker job red | Image build context copies a secret or data file, or `HEALTHCHECK` path wrong | Fix `.dockerignore` and the health path |

## 7. How the human verifies a push (every prompt, every time)

```bash
git push
gh run list --branch "$(git branch --show-current)" --limit 3   # needs the GitHub CLI; otherwise use the Actions tab
gh run watch --exit-status                                      # waits for the latest run; non-zero exit means red
gh run view --log-failed                                        # paste this output to the agent if red
```

Green means `ci-green` shows success for the commit you pushed. If red: paste the failing job's log to the agent in a Prompt 30a task. Do not start the next prompt on a red `main`.

## 8. What was validated, and what was not (2026-12-17)

| Checked | Result |
|---|---|
| Reference workflow linted with actionlint 1.7.12 and shellcheck | 0 errors |
| Action input names used in the workflow compared with each action's `action.yml` at the pinned SHA | all inputs exist |
| Tags and SHAs resolved from the repositories with `git ls-remote` | recorded in the YAML comments |
| gitleaks 8.30.1 archive checksum | matches the value in the workflow |
| `gitleaks git --redact --no-banner .` on a throwaway repository | exit 0 when clean, exit 1 with a planted realistic token |
| **Not checked** | The workflow has not run on GitHub. `setup-uv` and `pnpm/action-setup` behaviour with `server/` and `web/` subdirectories is unverified. The Makefile targets do not exist until Prompt 1. Playwright and Docker steps are untested. Branch-protection availability on the team's plan is unknown |


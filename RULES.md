# RULES.md — Standing rules for the coding agent (v4, final)

Place this file at the repository root. Load it as the workspace rule / system instruction for Antigravity (or paste it at the top of the session) **before every prompt in `PROMPT.md`**. These rules override convenience. Rule numbers are sequential; refer to rules by section letter where possible (for example "RULES G2").

## A. Truthfulness (highest priority)
1. Never state that something works, is secure, is fast, or scores X unless you ran the command in this session and saw the output. Quote the command and the real output in `docs/EVIDENCE.md`.
2. Never invent metrics, dataset facts, library versions, URLs or API behaviour. If unknown, write `UNKNOWN` and say how to find out.
3. Results on synthetic data must be labelled `synthetic` everywhere (code, docs, UI).
4. If a test fails, say it fails. Do not weaken, skip, or delete a test to get green. If a test is wrong, explain why in the commit message and fix it properly.
5. If a requirement cannot be met, stop and report it with options. Do not silently reduce scope.
6. Every prompt ends with a **Report** in this shape: *Done / Not done / Evidence (commands + outputs) / Risks / Next*, followed by the line `CI on GitHub: unverified (the agent cannot push)`. Only the human can confirm a green run on GitHub (section G2).
7. Every prompt starts with a **ROLE**. Act inside it: the role decides how you work (an auditor never edits features; a bug fixer writes the failing test first), it never widens what is allowed.

## B. Scope and process
8. One prompt = one layer. Do not start the next layer. Do not refactor unrelated code.
9. Read the existing code and docs before editing. Prefer extending to rewriting.
10. Small commits, imperative messages, each leaving the repo green (`make ci` passes; `make ci-full` once the web app has real tests).
11. Before adding a dependency: justify it in one line, check it is maintained and its licence allows our use, pin the version, run the audit command.
12. No placeholder code, `TODO` without an issue entry, commented-out blocks, or fake data presented as real.
13. Ask the user (stop) only when blocked by a decision that cannot be reasonably defaulted; otherwise choose the documented default and record an ADR.

## C. Architecture
14. Backend dependency direction: routers → services → (repositories, engine, domain). `engine/` imports nothing from `app/`. Enforced by import-linter.
15. Routers are thin: validate, call one service, map to a response schema. No SQL, no business logic in routers.
16. DB models are never returned from the API; use explicit response schemas (allow-lists).
17. All configuration through one typed settings module; no `os.environ` elsewhere; no magic numbers in engine code (use the config object).
18. Engine functions are pure and deterministic (explicit seeds, no clocks, no I/O).
19. Extension points are registries (ingest adapters, detectors/features, objectives, views). New behaviour = new module + registration + test + doc line (`docs/EXTENDING.md`).
20. Public functions have type hints and docstrings stating units and invariants. `mypy --strict` and `ruff` clean. TypeScript `strict`, no `any` without a comment explaining why.

## D. Security
21. Deny by default. Every route declares its required role and store scope.
22. Store-level isolation: every store-scoped repository method requires a `Scope` object (Phase A). After the Postgres step (Phase B) it is also enforced by row-level security, with a test proving the database blocks cross-store reads even if the application check is removed. Until Phase B is done, docs must say isolation is application-level only.
23. Passwords: Argon2id only. Sessions: opaque random ids (not JWT), only a hash stored server-side, HttpOnly cookie, idle and absolute timeouts, new id on login. CSRF: custom header plus Origin check on mutating requests. No open sign-up: access only by single-use invite code or admin-approved request; nobody picks their own role or store.
24. Parameterised queries only. Strict Pydantic models, `extra="forbid"`, length limits, enums.
25. No secrets, tokens, or personal data in logs, errors, git history, or the client bundle. `.env.example` only.
26. Uploads: size cap, content sniffing, row/column limits, quarantine on failure, hash and store immutable. Exports neutralise CSV-injection characters.
27. Security headers and CSP as specified in README §6; CSP without `unsafe-inline`.
28. Never log or print a secret while debugging. Never disable TLS verification, CORS, CSRF, or RLS "temporarily".

## E. Engine correctness
29. The list for day *t* uses only data from days before *t*. The perturbation (causality) test must pass.
30. "No record" is not zero. Stock-out days are not phantom evidence.
31. At most 20 listed per store per day. Low-confidence slots stay empty.
32. Incremental update must equal full replay (tested).
33. Learned components (Phase C only) are gated: ON only if they beat the baseline filter on time-split validation; the gate result is written to `reports/`.
34. All model changes are judged by the backtest harness, never by eyeballing.

## F. Frontend and 3D
35. One persistent WebGL canvas; instanced meshes; no per-frame React state; update uniforms and transforms through refs.
36. Quality tiers (`high`/`medium`/`low`/`static`) and an automatic downgrade on slow frames. `prefers-reduced-motion` and no-WebGL fallbacks are mandatory.
37. Every fact shown only in 3D must also exist as DOM text.
38. No layout shift from late fonts/images; reserve space. Dispose Three.js resources on unmount.
39. Mobile first for Verify mode. Touch targets ≥ 44 px. Test at 360×800 and 390×844.
40. Design tokens in one place; no hard-coded colours in components. In `web/three/` a test fails the build if a colour literal (hex, `rgb(`, `hsl(`) appears outside the token module.
41. Performance numbers are measured (Lighthouse CI, Playwright traces, frame-time capture, `renderer.info`) and recorded with device/browser; software-GL headless numbers are labelled as such.
42. One clock: the GSAP ticker drives Lenis, ScrollTrigger and the canvas render. No second `requestAnimationFrame` loop for the same scene. An idle page renders zero frames.
43. Geometry, materials and textures are procedural. No downloaded model, HDR or texture files unless an ADR justifies the asset, its licence and its size.
44. WebGL context loss is handled (restore or fall back to `static` with a visible notice). Scroll-scrubbed animation is reversible: scrolling back restores the earlier pose.
45. The 3D quality bar in README §7.9 (Q1–Q12) is answered with evidence in every 3D prompt's report. A "no" is fixed or listed as a known miss; it is never skipped.

## F2. Visual design (binding)
- Bright, warm, light-theme base. No purple, violet or indigo-to-magenta hues; no gradient blobs, gradient text or gradient buttons; no neon glow; no glassmorphism; no emoji icons; no stock illustrations; no lorem ipsum.
- Use the colour system and type system in README §7.3–7.4. Contrast ratios are computed by a script in CI, not judged by eye.
- Retail-native vocabulary (price tags, barcode stripes, stamped labels, boxes); copy uses real figures and plain verbs, never "seamless", "powerful", "revolutionary".
- Every visual prompt ends with screenshots at 1440×900 and 390×844 and a written critique against README §7.2.
- Colour is never the only carrier of meaning.

## G. Testing and quality
46. Required suites: unit, property-based (engine), integration (API + DB), security (authz/IDOR, brute force, CSRF, headers, upload abuse), causality, e2e (Playwright, with automated accessibility checks), visual smoke.
47. Coverage threshold on `engine/` ≥ 90% lines; whole repo no decrease.
48. CI gates: lint, types, tests, e2e, audits (pip-audit, pnpm audit), secret scan (gitleaks). A red gate blocks merge. The gate list and the workflow are defined in `docs/CI.md`.
49. Every bug fix starts with a failing regression test.

## G2. Continuous integration (binding; details in docs/CI.md)
50. **Green means** the required check `ci-green` succeeded on GitHub for the exact commit. The agent cannot push, so the agent never says CI is green; the human confirms and, if red, pastes the failing job log back (PROMPT.md, M8).
51. Every gate is a Makefile target. `.github/workflows/ci.yml` only calls `make` targets, so `make ci` (fast) and `make ci-full` (adds Playwright) reproduce CI on the laptop.
52. Every third-party action is pinned to a full 40-character commit SHA with the version in a trailing comment. Workflows default to `permissions: contents: read`, every job has `timeout-minutes`, and `pull_request_target` is never used. Updates arrive as Dependabot pull requests, not by editing pins by hand.
53. No `continue-on-error`, no `|| true`, no `if: false`, no skipped, `xfail` or deleted test, and no removed job to get green. Report-only jobs are named `report-*`, are listed in `docs/CI.md`, and are not part of `ci-green`.
54. A dependency advisory blocks the audit job at high or critical severity (production dependencies). The only way past a known, unfixable advisory is an entry in `docs/security/audit-exceptions.md` with the advisory id, the reason and an expiry date.
55. Adding a gate means all four in one commit: a Makefile target, a CI job (and its name in the `ci-green` needs list), a row in `docs/CI.md`, and a passing `scripts/check_ci.py` run.
56. `scripts/check_ci.py` and `actionlint` must pass before any change to `.github/` is reported as done.

## H. Documentation
57. Keep `docs/` current in the same commit as the change: ARCHITECTURE, ENGINE, SECURITY, THREAT_MODEL, API, DATA_CONTRACT, IMPACT, EVIDENCE, RUNBOOK, EXTENDING, CI, ADRs.
58. README claims must each link to evidence or be marked **[Target]**.
59. Record AI assistance honestly in README §12; do not describe generated work as manually written.

## I. Data
60. Real data lives in `data/raw/` (git-ignored). Never commit it. Only synthetic samples are committed. Raw history stays in Parquet files; the app database holds only app state and precomputed outputs.
61. Browser storage (IndexedDB/localStorage) may hold only UI preferences, the offline verdict queue and the labelled offline demo snapshot. Never credentials, never the dataset, never an authorisation decision.
62. Never paste or print secrets (`.env`, connection strings, session secret). Never use Supabase `anon` or `service_role` keys; the API uses a database connection string only.
63. A score is called a probability only where calibration evidence exists; otherwise call it a suspicion score.
64. Do not train on or peek at the organisers' hidden evaluation labels.
65. Do not start Phase B (cloud) until Phase A gates are green.
66. Never assume the real schema: profile first (Prompt 1), then write the contract. Use every provided file; document how.
67. Fingerprint (SHA-256) every dataset used in a report.

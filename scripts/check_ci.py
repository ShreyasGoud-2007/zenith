"""Validate GitHub Actions CI workflows against docs/CI.md and RULES.md G2."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Any

import yaml

SHA_PIN_RE = re.compile(r"^[^@]+@[0-9a-f]{40}\s+#\s*v?\d+")
MAKE_TARGET_RE = re.compile(r"\bmake\s+([a-zA-Z0-9_.-]+(?:\s+[a-zA-Z0-9_.-]+)*)")
FORBIDDEN_SNIPPETS = ("|| true", "pull_request_target")


def parse_makefile_targets(makefile_path: Path) -> set[str]:
    """Return declared targets in the root Makefile."""
    targets: set[str] = set()
    for line in makefile_path.read_text(encoding="utf-8").splitlines():
        if not line or line.startswith(("\t", "#", " ", ".")):
            continue
        if ":" in line:
            head = line.split(":", 1)[0].strip()
            for token in head.split():
                if not token.startswith("$"):
                    targets.add(token)
    return targets


def parse_ci_doc_jobs(ci_doc_path: Path) -> set[str]:
    """Extract documented job ids from the §2 table in CI.md."""
    jobs: set[str] = set()
    for line in ci_doc_path.read_text(encoding="utf-8").splitlines():
        if line.startswith("| `"):
            first_cell = line.split("|")[1].strip()
            for match in re.findall(r"`([a-z0-9-]+)`", first_cell):
                jobs.add(match)
    return jobs


def validate_workflow(
    workflow_path: Path,
    makefile_targets: set[str],
    documented_jobs: set[str],
) -> list[str]:
    """Return a list of rule violations for a GitHub Actions workflow file."""
    errors: list[str] = []
    raw_text = workflow_path.read_text(encoding="utf-8")

    for snippet in FORBIDDEN_SNIPPETS:
        if snippet in raw_text:
            errors.append(f"{workflow_path.name}: forbidden snippet '{snippet}' found")

    try:
        data: Any = yaml.safe_load(raw_text)
    except yaml.YAMLError as exc:
        return [f"{workflow_path.name}: invalid YAML: {exc}"]

    if not isinstance(data, dict):
        return [f"{workflow_path.name}: workflow root must be a mapping"]

    perms = data.get("permissions")
    if not isinstance(perms, dict) or perms.get("contents") != "read" or len(perms) != 1:
        errors.append(f"{workflow_path.name}: top-level permissions must be 'contents: read'")

    jobs = data.get("jobs")
    if not isinstance(jobs, dict) or not jobs:
        return [*errors, f"{workflow_path.name}: missing jobs mapping"]

    required_non_report: list[str] = []
    for job_id, job in jobs.items():
        if not isinstance(job, dict):
            errors.append(f"{workflow_path.name}: job '{job_id}' must be a mapping")
            continue

        if job_id not in documented_jobs:
            errors.append(f"{workflow_path.name}: job '{job_id}' missing from CI.md §2 table")

        if "permissions" in job and job["permissions"] != {"contents": "read"}:
            errors.append(f"{workflow_path.name}: job '{job_id}' elevates permissions")

        if not isinstance(job.get("timeout-minutes"), int):
            errors.append(f"{workflow_path.name}: job '{job_id}' missing integer timeout-minutes")

        if job.get("continue-on-error") is True:
            errors.append(f"{workflow_path.name}: job '{job_id}' sets continue-on-error: true")

        if job.get("if") is False or str(job.get("if", "")).strip().lower() == "false":
            errors.append(f"{workflow_path.name}: job '{job_id}' sets if: false")

        if job_id != "ci-green" and not str(job_id).startswith("report-"):
            required_non_report.append(str(job_id))

        steps = job.get("steps", [])
        if isinstance(steps, list):
            for idx, step in enumerate(steps):
                if not isinstance(step, dict):
                    continue
                if step.get("continue-on-error") is True:
                    errors.append(
                        f"{workflow_path.name}: job '{job_id}' step {idx} sets continue-on-error"
                    )
                if step.get("if") is False or str(step.get("if", "")).strip().lower() == "false":
                    errors.append(f"{workflow_path.name}: job '{job_id}' step {idx} sets if: false")
                uses = step.get("uses")
                if isinstance(uses, str) and not uses.startswith("./"):
                    # Match against raw line with comment preserved
                    pinned_ok = any(
                        uses in line and SHA_PIN_RE.search(line.split("uses:", 1)[1].strip())
                        for line in raw_text.splitlines()
                        if "uses:" in line
                    )
                    if not pinned_ok:
                        errors.append(
                            f"{workflow_path.name}: job '{job_id}' uses '{uses}' "
                            "must be pinned to a 40-hex SHA with trailing version comment"
                        )
                run_cmd = step.get("run")
                if isinstance(run_cmd, str):
                    for line in run_cmd.splitlines():
                        match = MAKE_TARGET_RE.search(line)
                        if match:
                            for target in match.group(1).split():
                                if target not in makefile_targets:
                                    errors.append(
                                        f"{workflow_path.name}: job '{job_id}' calls "
                                        f"unknown make target '{target}'"
                                    )

    ci_green = jobs.get("ci-green")
    if not isinstance(ci_green, dict):
        errors.append(f"{workflow_path.name}: missing aggregate job 'ci-green'")
    else:
        if str(ci_green.get("if", "")).strip() != "always()":
            errors.append(f"{workflow_path.name}: ci-green must have 'if: always()'")
        needs = ci_green.get("needs", [])
        needs_set = set(needs) if isinstance(needs, list) else {needs}
        missing_needs = sorted(set(required_non_report) - needs_set)
        if missing_needs:
            errors.append(
                f"{workflow_path.name}: ci-green needs missing jobs: {', '.join(missing_needs)}"
            )

    return errors


def main() -> int:
    """Validate all workflows under .github/workflows/."""
    repo_root = Path(__file__).resolve().parent.parent
    makefile_path = repo_root / "Makefile"
    ci_doc_path = repo_root / "docs" / "CI.md"
    if not ci_doc_path.exists():
        ci_doc_path = repo_root / "CI.md"

    workflows_dir = repo_root / ".github" / "workflows"
    workflow_files = sorted(workflows_dir.glob("*.yml")) + sorted(workflows_dir.glob("*.yaml"))
    if not workflow_files:
        print("No workflow files found under .github/workflows/", file=sys.stderr)
        return 1

    makefile_targets = parse_makefile_targets(makefile_path)
    documented_jobs = parse_ci_doc_jobs(ci_doc_path)

    all_errors: list[str] = []
    for wf in workflow_files:
        all_errors.extend(validate_workflow(wf, makefile_targets, documented_jobs))

    if all_errors:
        for err in all_errors:
            print(f"CI CHECK FAILED: {err}", file=sys.stderr)
        return 1

    print(f"CI check passed ({len(workflow_files)} workflow(s) validated).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

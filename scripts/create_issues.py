"""Idempotent GitHub labels, milestones, and issues creator using the gh CLI."""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
import time
from pathlib import Path

ISSUES_FILE = Path(__file__).parent / "issues.json"


def run_gh(args: list[str], check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["gh", *args],
        text=True,
        capture_output=True,
        check=check,
    )


def run_gh_with_retry(args: list[str], retries: int = 4) -> str:
    delay = 2.0
    for attempt in range(retries):
        proc = run_gh(args, check=False)
        if proc.returncode == 0:
            return proc.stdout.strip()
        err = proc.stderr.lower()
        if "rate limit" in err or "secondary rate" in err or "403" in err:
            print(f"Rate limit hit, sleeping {delay}s (attempt {attempt + 1}/{retries})...")
            time.sleep(delay)
            delay *= 2
            continue
        raise RuntimeError(f"gh {' '.join(args)} failed: {proc.stderr.strip()}")
    raise RuntimeError(f"gh {' '.join(args)} failed after {retries} retries")


def get_repo_nwo() -> str:
    out = run_gh_with_retry(["repo", "view", "--json", "nameWithOwner", "-q", ".nameWithOwner"])
    return out.strip()


def ensure_labels(labels: list[dict]) -> None:
    print(f"Creating/updating {len(labels)} labels...")
    for lbl in labels:
        run_gh_with_retry(
            [
                "label",
                "create",
                lbl["name"],
                "--color",
                lbl["color"],
                "--description",
                lbl.get("description", ""),
                "--force",
            ]
        )


def ensure_milestones(repo_nwo: str, milestones: list[dict]) -> dict[str, int]:
    print("Ensuring milestones...")
    raw = run_gh_with_retry(["api", f"repos/{repo_nwo}/milestones?state=all&per_page=100"])
    existing = {m["title"]: m["number"] for m in json.loads(raw)}
    for ms in milestones:
        if ms["title"] not in existing:
            created = run_gh_with_retry(
                [
                    "api",
                    f"repos/{repo_nwo}/milestones",
                    "-f",
                    f"title={ms['title']}",
                    "-f",
                    f"description={ms.get('description', '')}",
                ]
            )
            existing[ms["title"]] = json.loads(created)["number"]
            print(f"  Created milestone: {ms['title']}")
        else:
            print(f"  Milestone exists: {ms['title']}")
    return existing


def format_body(issue: dict, id_to_num: dict[str, int] | None = None) -> str:
    tasks_md = "\n".join(f"- [ ] {t}" for t in issue["tasks"])
    ac_md = "\n".join(f"- [ ] {a}" for a in issue["ac"])

    deps = issue.get("deps", [])
    if not deps:
        deps_line = "Blocked by: (none)"
    elif id_to_num:
        refs = [f"#{id_to_num[d]}" if d in id_to_num else d for d in deps]
        deps_line = "Blocked by: " + ", ".join(refs)
    else:
        deps_line = "Blocked by: " + ", ".join(deps)

    return (
        f"## Context\n{issue['context']}\n\n"
        f"## Tasks\n{tasks_md}\n\n"
        f"## Acceptance criteria\n{ac_md}\n\n"
        f"## Dependencies\n{deps_line}\n\n"
        f"## Notes\nSuggested role: `{issue['role']}`  ·  Size: `{issue['size']}`  ·  Milestone: {issue['milestone']}\n"
    )


def fetch_existing_issues(repo_nwo: str) -> dict[str, int]:
    raw = run_gh_with_retry(
        ["issue", "list", "--repo", repo_nwo, "--state", "all", "--limit", "500", "--json", "number,title"]
    )
    return {item["title"]: item["number"] for item in json.loads(raw)}


def main() -> None:
    data = json.loads(ISSUES_FILE.read_text(encoding="utf-8"))
    repo_nwo = get_repo_nwo()
    print(f"Target repository: {repo_nwo}")

    ensure_labels(data["labels"])
    ensure_milestones(repo_nwo, data["milestones"])
    existing_by_title = fetch_existing_issues(repo_nwo)

    id_to_num: dict[str, int] = {}
    for title, num in existing_by_title.items():
        m = re.match(r"^([A-Z]+-\d+):", title)
        if m:
            id_to_num[m.group(1)] = num

    created_count = 0
    for issue in data["issues"]:
        title = issue["title"]
        if title in existing_by_title:
            num = existing_by_title[title]
            id_to_num[issue["id"]] = num
            print(f"Skipping existing issue #{num}: {title}")
            continue

        body = format_body(issue, id_to_num=None)
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as tmp:
            tmp.write(body)
            tmp_path = Path(tmp.name)

        try:
            args = [
                "issue",
                "create",
                "--repo",
                repo_nwo,
                "--title",
                title,
                "--body-file",
                str(tmp_path),
                "--milestone",
                issue["milestone"],
            ]
            for lbl in issue["labels"]:
                args.extend(["--label", lbl])

            url = run_gh_with_retry(args)
            num = int(url.rstrip("/").split("/")[-1])
            id_to_num[issue["id"]] = num
            created_count += 1
            print(f"Created #{num}: {title}")
        finally:
            tmp_path.unlink(missing_ok=True)

        time.sleep(1.0)

    # Second pass: resolve dependency IDs to #N
    print("Running second pass to link dependency issue numbers...")
    updated_deps = 0
    for issue in data["issues"]:
        if not issue.get("deps"):
            continue
        num = id_to_num.get(issue["id"])
        if not num:
            continue
        body = format_body(issue, id_to_num=id_to_num)
        with tempfile.NamedTemporaryFile("w", suffix=".md", delete=False, encoding="utf-8") as tmp:
            tmp.write(body)
            tmp_path = Path(tmp.name)
        try:
            run_gh_with_retry(["issue", "edit", str(num), "--repo", repo_nwo, "--body-file", str(tmp_path)])
            updated_deps += 1
        finally:
            tmp_path.unlink(missing_ok=True)
        time.sleep(0.5)

    print(f"Done. Created {created_count} new issues; updated dependencies on {updated_deps} issues.")


if __name__ == "__main__":
    main()

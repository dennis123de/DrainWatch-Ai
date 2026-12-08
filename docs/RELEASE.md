# Demo release freeze and bug triage

## Feature freeze

The Day 3 feature freeze begins when `v0.1-demo` is pushed from the reviewed
`main` build. Create the tag after the release gate and its workflow have merged:

```bash
git switch main
git pull --ff-only
git tag -a v0.1-demo -m "DrainWatch AI demo release"
git push origin v0.1-demo
```

After the tag exists, merge only bug fixes. Each fix must have a GitHub issue
labeled `type:bug`, and its pull request must carry the same label and link that
issue with a closing reference such as `Fixes #123`. The `Post-demo feature
freeze` check reports a failure when these requirements are not met. Require
the `Post-demo feature freeze / enforce` status check in the `main` branch
protection rules so a failing check blocks merges. If a PR was already open
when the tag was created, rerun its check or update the PR so the policy is
evaluated against the release tag.

Do not add features, enhancements, or visual polish after the freeze. Report
new problems as bug issues and use the triage levels below to decide what to
fix before judging.

## Demo impact triage

Rank open bugs by the highest affected demo step:

| Priority | Demo impact | Examples |
| --- | --- | --- |
| P0 — blocker | The app cannot start or the core walkthrough cannot finish, including its offline fallback. | API/frontend unavailable; report flow cannot be demonstrated; map or plan fails to load. |
| P1 — major | A core step works only with a workaround or gives materially misleading output. | QR link opens the wrong page; a cleanup plan is missing; heuristic estimates are presented as measured facts. |
| P2 — minor | The walkthrough remains clear and usable, with a small visual or edge-case defect. | Minor spacing issue; nonessential text or icon defect. |

Fix P0 bugs first, then P1, then P2. Record the priority and affected demo step
in each bug issue. Reassess after each fix and keep lower-impact work out of the
freeze window when time is short.

## Current triage snapshot

As of 2026-12-08, the repository has no open issues labeled `type:bug`, so there
are no reported bugs to rank. Recheck the open bug list when the Day 3 freeze
starts; an empty list is not a substitute for the end-to-end demo check.

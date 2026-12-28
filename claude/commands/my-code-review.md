---
description: Review a GitHub PR, write a report, and publish the review after you confirm
argument-hint: [pr-number | pr-url | branch | blank for the current branch's PR]
allowed-tools: Read, Bash, Grep, Glob, Task
---

# PR Review

> Workflow adapted from affaan-m/ECC. Orchestrates the `code-reviewer` agent using the `benny-cheng:code-review-and-quality` skill methodology.

**Input**: $ARGUMENTS

This command reviews pull requests only. For uncommitted local changes, use the built-in `/code-review`.

---

## Required Resources

- **Agent** `code-reviewer` — executor with confidence-based filtering, Pre-Report Gate, and a false-positive skip list. Dispatch via the Task tool in Phase 3.
- **Skill files** from the `benny-cheng` plugin, one per review axis:

| Skill | Drives |
|---|---|
| `code-review-and-quality` | The five-axis method, change sizing, approval standard |
| `security-and-hardening` | Security axis |
| `code-simplification` | Readability & Simplicity axis |
| `performance-optimization` | Performance axis |

These skills are manual-only (`disable-model-invocation: true`), so the Skill tool refuses them. The user has approved this command reading their `SKILL.md` files directly. Resolve the directory at run time, because it changes with every plugin update:

```bash
jq -r '.plugins["benny-cheng@skills"][0].installPath + "/skills"' ~/.claude/plugins/installed_plugins.json
```

If a file is missing, say which one in the report and continue without it.

---

## Workflow

### Phase 1 — FETCH

Parse `$ARGUMENTS`:

| Input | Action |
|---|---|
| Number (e.g. `42`) | Use as PR number |
| URL (`github.com/.../pull/42`) | Extract PR number |
| Branch name | Resolve via `gh pr list --head <branch>` |
| Blank | Resolve via `gh pr view --json number` |

```bash
gh pr view <NUMBER> --json number,title,body,author,baseRefName,headRefName,changedFiles,additions,deletions
gh pr diff <NUMBER>
```

If PR not found, stop and suggest `/code-review` for local changes. Store metadata for later phases.

### Phase 2 — CONTEXT

1. Read the repo's `CLAUDE.md` and `.claude/rules/`, plus `~/.claude/rules/<lang>/*.md` for each language the PR touches (`golang`, `python`, `rust`, `typescript`, `web`).
2. Check `.claude/plans/`, `.claude/reviews/`, `tasks/todo.md` for related context.
3. Parse PR description for goals, linked issues, test plans.
4. Categorize changed files: source / test / config / docs.
5. Resolve the four `SKILL.md` paths above and read `code-review-and-quality`.

### Phase 3 — DELEGATE

Fetch full file contents at the PR head revision:

```bash
gh pr diff <NUMBER> --name-only | while IFS= read -r file; do
  gh api "repos/{owner}/{repo}/contents/$file?ref=<head-branch>" --jq '.content' | base64 -d
done
```

Dispatch the `code-reviewer` agent via Task tool with:

- PR metadata (title, intent, base/head refs)
- Full file contents at head revision (not just diff hunks)
- Absolute paths of the project rules found in Phase 2
- Absolute paths of the four `SKILL.md` files, with the axis each one drives, and an instruction to read them first. The agent has no Skill tool, so names alone are not enough
- Instruction to produce findings per the five-axis framework and the agent's Pre-Report Gate, labelled with the agent's severity scale (see [Severity](#severity))

Do not re-review on top of the agent's findings.

### Phase 4 — VALIDATE (Go projects)

If `go.mod` exists at repo root, check out the PR locally if needed, then run:

```bash
go vet ./...
golangci-lint run ./... 2>/dev/null  # if installed
go test -race -cover ./...
go build ./...
```

Record pass/fail for each. Non-Go projects: skip and note in the report.

### Phase 5 — DECIDE

Apply the [Decision Matrix](#decision-matrix) below.

Special cases:
- Draft PR → always **COMMENT** (never approve/block).
- Docs/config-only PR → lighter review.
- Explicit `--approve` / `--request-changes` flag → override decision (still report all findings).

### Phase 6 — REPORT

Write artifact to `.claude/reviews/pr-<NUMBER>-review.md`:

```markdown
# PR Review: #<NUMBER> — <TITLE>

**Reviewed**: <date>
**Author**: <author>
**Branch**: <head> → <base>
**Decision**: APPROVE | APPROVE WITH COMMENTS | REQUEST CHANGES | BLOCK

## Summary
<1-2 sentence assessment>

## Findings
<agent output, grouped by severity: CRITICAL / HIGH / MEDIUM / LOW>

## Validation Results

| Check | Result |
|---|---|
| go vet | Pass / Fail / Skipped |
| golangci-lint | Pass / Fail / Skipped |
| go test -race -cover | Pass / Fail / Skipped |
| go build | Pass / Fail / Skipped |

## Files Reviewed
<list with change type: Added / Modified / Deleted>
```

### Phase 7 — PUBLISH

**Ask before publishing.** Show the decision, the summary, and every inline comment that would be posted, then wait for the user's explicit yes. Until then, post nothing to GitHub. `--approve` and `--request-changes` choose the decision; they do not replace this confirmation. If the user declines, keep the local report and go to Phase 8.

```bash
# APPROVE
gh pr review <NUMBER> --approve --body "<summary>"

# REQUEST CHANGES
gh pr review <NUMBER> --request-changes --body "<summary with required fixes>"

# COMMENT (draft PR or BLOCK)
gh pr review <NUMBER> --comment --body "<summary>"
```

Inline comments on specific lines:

```bash
gh api "repos/{owner}/{repo}/pulls/<NUMBER>/comments" \
  -f body="<comment>" \
  -f path="<file>" \
  -F line=<line-number> \
  -f side="RIGHT" \
  -f commit_id="$(gh pr view <NUMBER> --json headRefOid --jq .headRefOid)"
```

Batch multiple inline comments in one review:

```bash
gh api "repos/{owner}/{repo}/pulls/<NUMBER>/reviews" --input review.json
# review.json: {"event": "COMMENT", "body": "<overall summary>",
#               "comments": [{"path": "file", "line": N, "side": "RIGHT", "body": "comment"}, ...]}
```

### Phase 8 — OUTPUT

```
PR #<NUMBER>: <TITLE>
Decision: <APPROVE | APPROVE WITH COMMENTS | REQUEST CHANGES | BLOCK>

Issues: <critical> critical, <high> high, <medium> medium, <low> low
Validation: <pass>/<total> checks passed

Artifacts:
  Review: .claude/reviews/pr-<NUMBER>-review.md
  GitHub: <PR URL> (published | not published)

Next steps:
  - <contextual suggestions based on decision>
```

---

## Decision Matrix

| Condition | Decision |
|---|---|
| Zero CRITICAL/HIGH, validation passes | **APPROVE** |
| Only MEDIUM/LOW, validation passes | **APPROVE WITH COMMENTS** |
| Any HIGH, or validation failures | **REQUEST CHANGES** |
| Any CRITICAL | **BLOCK** |

### Severity

Use the `code-reviewer` agent's scale everywhere: findings, report, and decision. The skill files label severity differently; translate as follows:

| Skill label | Severity |
|---|---|
| `Critical:` | CRITICAL |
| no prefix (required) | HIGH |
| `Optional:` / `Consider:` | MEDIUM |
| `Nit:` | LOW |
| `FYI` | Not a finding; mention in the summary |

---

## Edge Cases

- **No `gh` CLI, or not logged in** → Stop and tell the user.
- **Diverged branches** → Suggest `git fetch origin && git rebase origin/<base>` before review.
- **Large PRs (>50 files or >1000 lines)** → The skill recommends splitting. Warn the user and prioritize source > tests > config/docs.
- **Non-Go repo** → Skip Phase 4 with note; review still proceeds.
- **Agent returns zero findings** → A clean review is valid. Approve without manufacturing nits (skill's "Common Rationalizations" section).

---

## Merge Policy

CRITICAL or HIGH issues block merge. Never approve code containing security vulnerabilities. Refer to the `benny-cheng:code-review-and-quality` skill for the full approval standard.

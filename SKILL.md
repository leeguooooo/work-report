---
name: work-report
description: Write a daily or weekly work report using git commits. Use when the user asks to write or send a daily report/standup or weekly report, especially "日报", "发日报", "周报", "发周报", "daily report", "weekly report", or "work report".
---

# Work Report

## Daily report: collect first

If `~/.config/work-report/rules.md` exists, read it before writing. It holds the user's own rules (grouping, where to post, wording) and overrides this file.

```bash
scripts/daily_collect.py            # gather everything since the last finalized report; save the output to a file and read all of it
scripts/daily_collect.py --mark     # after the user accepts the report: move the cutoff to the moment of that collection
```

It prints previous reports, merges into the deploy branch, releases, commits in other repos, edited Lark docs, notes folders, and sent Lark messages. Settings are in `~/.config/work-report/config.json` (see README).

- Include work that left no merged commit: investigations, operations, plans, documents, reviewing others' code, open PRs.
- State progress truthfully: commits marked 未合 are "PR 已提，待上线", plans not carried out are "待执行".
- Drop items already in a previous report.
- If the last section (读取问题) lists failures, fill the gap or tell the user what is missing.
- Never put secrets, unfixed vulnerability details or links to restricted documents in a report. Masking in the script is best effort.

Without this setup, use the commit scan below.

## Workflow

- Determine local date and format as `MM.DD` (no year).
- Decide daily vs weekly based on the user's request.
- Confirm the workspace root path for scanning multiple repos; if the user hasn't provided one, first check WORK_REPORT_ROOT or CODEX_WORK_ROOT, then ask.
- For daily reports, collect git commit subjects by author across all repos under the target root, grouped by project (repo).
  - Prefer using `scripts/git_today_commits.sh --root <path> --period daily --group-by-repo`.
  - If needed, run manually per repo: `git log --since=midnight --author "<name>" --pretty=format:%s`.
  - Rewrite commit subjects into concise Chinese items and then turn them into a numbered list under each project (avoid English output); replace low-value or sensitive phrases (e.g., "解决冲突") with business-friendly wording (e.g., "代码集成与稳定性维护").
  - If there are no commits, ask the user for manual items.
- For weekly reports, summarize git commits into concise Chinese items grouped by project (do not require user input unless there are no commits).
  - Prefer using `scripts/git_today_commits.sh --root <path> --period weekly --group-by-repo`.
  - Convert commit subjects into 1-5 Chinese summary items per project (merge similar changes).
- Only treat directories with a `.git` folder or file as projects. Ignore non-git directories. Include nested repos under the root.

## Script

Use `scripts/git_today_commits.sh` to list commit subjects.

- If you're not in this skill directory, call it from wherever the skill is installed: `~/.claude/skills/work-report/scripts/git_today_commits.sh`, `~/.agents/skills/work-report/scripts/git_today_commits.sh`, or `~/.codex/skills/work-report/scripts/git_today_commits.sh` (`$CODEX_HOME/skills/...`).
- `--root <path>` is required unless `--repo` is provided or WORK_REPORT_ROOT/CODEX_WORK_ROOT is set.
- Default author comes from `git config --global user.name`, then `git config --global user.email`.
- Use `--root <path>` to target a different root folder.
- Use `--repo <path>` to target a single repo.
- Use `--author "Name"` to override author.
- Use `--period daily|weekly` to pick the time range.
- Use `--since "<expr>"` to override the time range (e.g., "yesterday").
- Use `--with-repo` to prefix each item with the repo name.
- Use `--group-by-repo` to output sections grouped by repo for easier report formatting.
- Commits are collected across all branches by default (`git log --all`). Use `--no-all` to limit to the current branch.
- Normalization is enabled by default to make items more business-friendly; use `--no-normalize` to keep raw commit subjects.

## ZenTao bug ids

Commits and PRs that fix a ZenTao (禅道) bug carry its id: `（禅道 #8874）` at the end of the subject, and `zt8874` in the branch name (a merge commit only has the branch name). Keep these ids in the report so readers can trace each item back to its bug.

- The script extracts ids from `禅道 #<n>` in subjects and `zt<n>` in branch names, and appends `（禅道 #8874）` to the item, in both normalized and `--no-normalize` output. Multiple ids become `（禅道 #8874 #8875）`.
- When rewriting items into Chinese, keep the `（禅道 #…）` suffix verbatim at the end of the line. When merging several commits into one item, merge their ids into one suffix.
- Do not invent ids; only show ids that come from the commits.

## Output format

Use "今日工作总结" as the header text for daily reports. When the script outputs bullets, convert them into a numbered list.

```
MM.DD 今日工作总结
<项目A>
1.<item>
2.<item>（禅道 #8874）
<项目B>
1.<item>
```

Use "本周工作总结" as the header text for weekly reports. Weekly items are a Chinese summary derived from git commits. The time range should follow the natural week starting Monday.

```
MM.DD-MM.DD 本周工作总结
<项目A>
1.<item>
2.<item>
<项目B>
1.<item>
```

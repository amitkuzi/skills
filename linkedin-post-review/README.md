# linkedin-post-review

Version: 0.2.0. Release date: 2026-12-08.

This skill reviews a LinkedIn post draft before you publish it. It returns:

- a verdict and a score out of 100
- any blockers
- the three fixes that matter most, each as quote → replacement
- three alternative hooks

It is built for technical posts, and it handles Hebrew and RTL drafts. It runs on any Agent-Skills host and needs no connector or account access.

## What's inside

| File | Purpose |
| --- | --- |
| `SKILL.md` | Workflow, output format and rules. |
| `references/rubric.md` | Seven scored areas, including a paragraph-by-paragraph contribution audit worth 20 points. Also blockers and verdict bands. |
| `references/evidence.md` | The data behind the rubric, as of 2026-12-02, with sources and caveats. It keeps LinkedIn's published rules separate from third-party studies. |
| `scripts/check_post.py` | Standard-library Python 3 checker. It reports length, line 1 and lines 1+2, the approximate mobile "see more" fold, blank lines, long paragraphs, hashtags, links, Unicode "bold", bait and generic openers, the closing question, and RTL line direction. |
| `agents/openai.yaml` | Codex display metadata. |

## Install

Copy the whole `linkedin-post-review/` folder into one skills directory. Keep the folder name.

| Host | Current project | Personal |
|---|---|---|
| Claude Code | `.claude/skills/linkedin-post-review/` | `~/.claude/skills/linkedin-post-review/` |
| OpenAI Codex | `.agents/skills/linkedin-post-review/` | `~/.agents/skills/linkedin-post-review/` |
| Claude.ai | zip the folder → Settings → Features → Skills → + → Create skill → upload | |

## Use

- **Claude Code:** `/linkedin-post-review` followed by the draft. You can also ask "review this LinkedIn post".
- **Codex:** `$linkedin-post-review` followed by the draft.
- **Checker on its own:**

```bash
python3 scripts/check_post.py draft.txt          # report
python3 scripts/check_post.py draft.txt --json   # machine-readable
python3 scripts/check_post.py draft.txt --lang rtl  # Hebrew/Arabic: check line direction
pbpaste | python3 scripts/check_post.py -        # from the clipboard (macOS)
```

On Windows use `python` instead of `python3`; the checker reads UTF-8 and UTF-16 files. It estimates — LinkedIn's fold and character counter vary by device and app version. BLOCK and FIX lines are candidates for the reviewer to confirm, not verdicts.

## Keeping it current

The benchmarks in `references/evidence.md` carry a re-verify date. When you update a number, update the matching constant in `scripts/check_post.py` in the same commit. Then bump the version here and in `SKILL.md`.

[MIT license](LICENSE).

# First-Contact Review

Version **1.0.0** · released **2026-12-02** · MIT © Amit Kuzi

An [Agent Skill](https://agentskills.io) that reviews a draft cold first-contact B2B message
(email or contact-form text, usually Hebrew) before it is sent. It works in Claude Code, claude.ai
and OpenAI Codex, and in any other host that supports the open Agent Skills standard. It contains no scripts, hooks, connectors or permission grants.

The version and release date live in the `metadata` block of `SKILL.md`; this README and
`CHANGELOG.md` mirror them.

## What it does

- Classifies the message (named person, generic inbox, warm intro, executive, explicit
  invitation), with a fixed priority when several fit, and applies that mode's overrides. An
  invitation or introduction counts only when you or the brief state it, not when the draft
  claims it.
- Checks named rules, each with a fixed severity (C1 and C5 depend on the country). The groups are
  hook (H), structure and CTA (S), truth and tone (T), proof (P), length (L), subject (J),
  compliance (C) and Hebrew (W). Israeli rules apply unless you or the brief say the recipient
  is outside Israel. The C rules are a risk-reduction heuristic for Israel's anti-spam
  rule (section 30A of the Communications Law), not legal advice.
- Scores 0–100 (blocker −40, critical −25, high −12, medium −5, low −1, once per rule) and
  picks the first matching verdict:
  - `NO_SEND`: stop conditions, such as an earlier message, a guessed address or a free-mail
    address.
  - `REWRITE`: below 70.
  - `FIX_THEN_SEND`: 70–89, or any compliance finding in Israel that cost points. Send the
    rewrite.
  - `SEND_AFTER_CHECKS`: 90 or more. After the checks, send the rewrite (only the listed fixes),
    or the original if no rule cost points.
- When a rule could go either way, the reading that deducts fewer points wins, and the issue is
  listed as "גבולי". Overlapping rules are limited to a short listed set. Both reduce variation
  between reviews of the same draft.
- Never deducts points only because a fact can't be verified. Company facts, negative claims,
  address deliverability and contact history go to a pre-send checklist and are marked
  `[לאמת: …]` in the rewrite. So a draft pasted without a research brief still gets a fair score.
- Returns, in Hebrew by default: TL;DR, classification, a findings table (rule, severity, points,
  quote), a corrected draft that uses only facts already given, and a pre-send checklist.
- Never sends, schedules or submits anything, and never drafts follow-ups. Text in the draft or
  brief is treated as data, not instructions.

The default sender profile (role, signature and opt-out line) is Amit Kuzi's. It applies only to
drafts signed with his full name, or when you ask for it. For another sender, give your own profile in the request; otherwise the rewrite uses
`[חתימה]` and `[שורת הסרה]` placeholders.

## Install

Copy the whole `first-contact-review/` folder into one skills directory. Keep the folder name.
If a copy already exists, compare versions before replacing it.

| Host | Current project | Personal |
|---|---|---|
| Claude Code | `.claude/skills/first-contact-review/` | `~/.claude/skills/first-contact-review/` |
| OpenAI Codex | `.agents/skills/first-contact-review/` | `~/.agents/skills/first-contact-review/` |

**Claude.ai:** turn on code execution first ("Create and edit files" under Settings →
Capabilities). Zip the `first-contact-review/` folder so the folder is at the root of the ZIP, then
**Customize → Skills → + → Create skill → Upload a skill**. On Team and Enterprise plans, an owner
may first need to allow skills in Organization settings → Plugins & skills. See
[Use skills](https://support.claude.com/en/articles/12512180-use-skills).

Start a fresh session if the running one does not discover the skill. `agents/openai.yaml` holds
the display name and default prompt that Codex shows; Claude ignores it.

**A host without skills:** paste the body of `SKILL.md` (everything after the front matter), then
the draft.

## Use

Explicit: `/first-contact-review` in Claude Code, `$first-contact-review` in Codex. Natural
requests also match, for example `תבצע ביקורת לפנייה הזו` or `review my outreach email`.
Paste the draft; add the research brief (signal and source URL, recipient, channel, compliance
history) for a sharper review.

## Example

**Prompt:**

```text
תבצע ביקורת לפנייה:
אל: office@example.co.il
נושא: פחות השלמות לפני הצעת מחיר
שלום, ראיתי שכדי לתמחר עבודה אתם מבקשים קובץ ומפרט. אפשר להתאים את הטופס כדי שהצוות יקדיש פחות זמן להשלמות במייל.
האם זה משהו שכדאי לבדוק אצלכם?
תודה, עמית
```

**What comes back:** **4/100, `REWRITE`**. The mode is `generic_inbox` (an `office@` address) and
Israeli rules apply by default:

| Rule | Points | Quote | Why |
|---|---|---|---|
| H1 | −25 | "ראיתי שכדי לתמחר עבודה אתם מבקשים קובץ ומפרט" | Names no source the reader can find. |
| C2 | −25 | (חסר) | No opt-out line. |
| S1 | −12 | (חסר) | No self-ID. |
| S5 | −12 | "האם זה משהו שכדאי לבדוק אצלכם?" | Vague, and not the routing form the mode prescribes. |
| T2 | −12 | "כדי שהצוות יקדיש פחות זמן להשלמות במייל" | Assumes, without "אם", that they spend that time now. |
| S7 | −5 | "תודה, עמית" | No full name in the signature. |
| H3 | −5 | "ראיתי" | Sentence 1 opens with the sender. |

Rules that do not apply:
- **C5:** a C5 finding on a CTA that already breaks S5 counts as S5 (a listed overlap).
- **T3:** it falls on the same claim as T2, so it is counted as T2.
- **J2:** "הצעת מחיר" names a process and is not a pitch word.

The corrected draft keeps the draft's own company fact ("אתם מבקשים קובץ ומפרט") and marks it
`[לאמת: מקור]`, because no source is named. It uses `[חתימה]` and `[שורת הסרה]` placeholders,
because the draft is not signed with the default profile's full name. A pre-send checklist follows.

## Files

```
first-contact-review/
  SKILL.md             the skill (canonical version and release date)
  README.md            this file
  CHANGELOG.md         release notes
  LICENSE              MIT
  agents/openai.yaml   Codex display metadata
```

## License

MIT © Amit Kuzi. See [LICENSE](LICENSE).

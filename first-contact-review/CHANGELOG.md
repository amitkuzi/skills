# Changelog

## 1.0.0 — 2026-12-02

- First release. Reviews a draft first-contact B2B message (email or contact form, usually
  Hebrew) before it is sent.
- Five case modes with a fixed priority. An invitation or introduction counts only when the user
  or brief states it.
- Named rules, each with a fixed severity (C1 and C5 depend on the country): hook (H), structure
  and CTA (S), truth and tone (T), proof (P), length (L), subject (J), compliance (C) and Hebrew
  (W). The C rules are a risk heuristic for Israel's section 30A, not legal advice.
- 0–100 score with one deduction per rule and an ordered verdict: `NO_SEND`, `REWRITE`,
  `FIX_THEN_SEND`, `SEND_AFTER_CHECKS`. Unverifiable facts never cost points; they go to a
  pre-send checklist.
- Output: a findings table (rule, severity, points, exact quote), a corrected draft limited to
  facts already given, and a pre-send checklist.
- Works in Claude and Codex (`agents/openai.yaml` holds the Codex display metadata).

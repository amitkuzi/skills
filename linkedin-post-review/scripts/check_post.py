#!/usr/bin/env python3
"""Measure a LinkedIn post draft: lengths, the "see more" fold, formatting and risk signals.

Usage:
    python3 check_post.py post.txt                # human-readable report
    python3 check_post.py post.txt --json         # machine-readable report
    python3 check_post.py post.txt --lang rtl     # force the right-to-left line checks
    cat post.txt | python3 check_post.py -        # read from stdin

Standard library only (Python 3.8+). Reads UTF-8 (with or without BOM) and UTF-16 files.
Every number is an estimate: LinkedIn's counter and fold change by device, app version and
whether the post has media. Statuses: BLOCK = likely blocker, confirm in context;
FIX = worth fixing; WARN = judge in context; OK. Thresholds are documented in
references/evidence.md (see "Script constants"); change them there and here together.
"""
import argparse
import json
import re
import sys
import unicodedata

MOBILE_FOLD_CHARS = 140
MOBILE_FOLD_LINES = 3
DESKTOP_FOLD_CHARS = 210
HOOK_IDEAL_CHARS = 40
LENGTH_BAND = (1300, 2500)
SHORT_POST_CHARS = 400
POST_LIMIT_CHARS = 3000
MAX_HASHTAGS = 3
MAX_EMOJI = 3
LONG_PARAGRAPH_CHARS = 300
LONG_PARAGRAPH_SENTENCES = 2
LONG_PARAGRAPH_MIN_CHARS = 200
RTL_SHARE = 1 / 3

QUOTE = "['\"“”‘’״׳]?"
BAIT_RE = re.compile(
    r"\b(?:comment|type|reply|write)\s+" + QUOTE + r"(?:yes|me|agree)" + QUOTE + r"(?:\s|[!.,]|$)"
    r"|\blike\s+(?:this\s+(?:post\s+)?)?if\s+you\s+agree\b"
    r"|\btag\s+(?:someone|a\s+friend|a\s+colleague)\s+who\b"
    r"|\bshare\s+(?:this\s+)?if\s+you\b"
    r"|(?:כתבו|הגיבו|תגיבו|רשמו)\s+" + QUOTE + r"(?:כן|אני|מסכים|מסכימה)" + QUOTE
    + r"|(?:לייק|עשו\s+לייק)\s+אם\s+(?:אתם\s+)?מסכימ"
    r"|תייגו\s+(?:מישהו|חבר|חברה)\s+(?:ש|ה)",
    re.IGNORECASE,
)
GENERIC_OPENER_RE = re.compile(
    r"\b(?:i'?m|i\s+am|we'?re|we\s+are)\s+(?:so\s+)?(?:excited|thrilled|happy|proud|delighted)\s+to\s+(?:share|announce)"
    r"|\b(?:excited|thrilled|happy|proud)\s+to\s+(?:share|announce)"
    r"|\bin\s+today['’]s\b|\bhot\s+take\b|\bunpopular\s+opinion\b"
    r"|(?:שמח|שמחה|שמחים|גאה|גאים|נרגש|נרגשת)\s+(?:לשתף|להודיע|לבשר)"
    r"|בעולם\s+של\s+היום|בעידן\s+(?:של\s+היום|ש)",
    re.IGNORECASE,
)
URL_RE = re.compile(r"(https?://\S+|www\.\S+)", re.IGNORECASE)
HASHTAG_RE = re.compile(r"(?<![\w&])#(?!\d+\b)[\w+#-]+")
MENTION_RE = re.compile(r"(?<![\w.])@\w[\w.-]*")
LIST_LINE_RE = re.compile(r"^\s*(?:[-•*▪►–]|\d+[.)])\s")
LIST_MARKER_RE = re.compile(r"^\s*\d+[.)]\s", re.MULTILINE)
NUMBER_RE = re.compile(r"(?<![\w#])\d[\d,.]*%?")
SENTENCE_END_RE = re.compile(r"[.!?؟…]+(?:\s|$)")
BIDI_CONTROLS = {"‎", "‏", "؜"} | {chr(c) for c in range(0x202A, 0x202F)} | {chr(c) for c in range(0x2066, 0x206A)}
TRAILING_DECOR_RE = re.compile(r"[\s\"'”’»)\]‍️]+$")


class InputError(Exception):
    pass


# ---------- input ----------

def decode(raw):
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")):
        return raw.decode("utf-16", errors="replace")
    return raw.decode("utf-8-sig", errors="replace")


def load_text(path):
    try:
        raw = sys.stdin.buffer.read() if path == "-" else open(path, "rb").read()
    except OSError as error:
        raise InputError(f"cannot read {path}: {error.strerror}")
    text = decode(raw).replace("\r\n", "\n").replace("\r", "\n").strip("\n")
    if not text.strip():
        raise InputError("empty input - paste the post text into a UTF-8 file")
    return text


# ---------- direction ----------

def strong_direction(text):
    """'rtl', 'ltr' or None for the first strong character, as a renderer decides a line's direction.

    An RLM/LRM mark at the start counts: it is the usual fix that forces a line's direction.
    """
    for char in text:
        kind = unicodedata.bidirectional(char)
        if kind in ("R", "AL"):
            return "rtl"
        if kind == "L":
            return "ltr"
    return None


def post_direction(text, forced):
    if forced in ("rtl", "ltr"):
        return forced
    letters = [c for c in text if c not in BIDI_CONTROLS and unicodedata.bidirectional(c) in ("R", "AL", "L")]
    rtl = sum(1 for c in letters if unicodedata.bidirectional(c) in ("R", "AL"))
    return "rtl" if letters and rtl / len(letters) >= RTL_SHARE else "ltr"


def is_hashtag_line(line):
    tokens = line.split()
    return bool(tokens) and all(token.startswith("#") for token in tokens)


def direction_breaks(lines, direction):
    """In an RTL post, text lines whose first strong letter is Latin usually align left."""
    if direction != "rtl":
        return []
    return [
        {"line": number, "text": line.strip()[:60], "hashtags_only": is_hashtag_line(line)}
        for number, line in enumerate(lines, start=1)
        if line.strip() and strong_direction(line.strip()) == "ltr"
    ]


# ---------- hook and fold ----------

def hook_metrics(lines):
    content = [i for i, line in enumerate(lines) if line.strip()]
    first = content[0]
    line1 = lines[first].strip()
    second = content[1] if len(content) > 1 else None
    line2 = lines[second].strip() if second is not None else ""
    return {
        "line1": line1,
        "line1_chars": len(line1),
        "line2": line2,
        "lines_1_2_chars": len(line1) + (1 + len(line2) if line2 else 0),
        "blank_between": first + 1 < len(lines) and not lines[first + 1].strip() and second is not None,
    }


def mobile_visible(lines):
    """Approximate what shows above "see more" on mobile: ~140 chars or ~3 lines, whichever is first."""
    shown, used = [], 0
    for line in lines[:MOBILE_FOLD_LINES]:
        room = MOBILE_FOLD_CHARS - used
        if room <= 0:
            break
        shown.append(line[:room])
        used += len(line) + 1
    return "\n".join(shown)


# ---------- paragraphs ----------

def paragraphs(text):
    return [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]


def prose_runs(block):
    """Runs of consecutive non-list lines inside a block; list items are judged as items."""
    runs, current = [], []
    for line in block.split("\n"):
        if LIST_LINE_RE.match(line):
            if current:
                runs.append("\n".join(current))
            current = []
        else:
            current.append(line)
    if current:
        runs.append("\n".join(current))
    return [run for run in runs if run.strip()]


def sentence_count(run):
    return max(1, len(SENTENCE_END_RE.findall(run + " ")))


def is_long(run):
    chars = len(run)
    return chars > LONG_PARAGRAPH_CHARS or (sentence_count(run) > LONG_PARAGRAPH_SENTENCES and chars > LONG_PARAGRAPH_MIN_CHARS)


def long_paragraphs(paras):
    return [
        {"index": i + 1, "chars": len(run), "sentences": sentence_count(run), "start": run[:50]}
        for i, block in enumerate(paras)
        for run in prose_runs(block)
        if is_long(run)
    ]


# ---------- characters and phrases ----------

def is_fake_styled(char):
    code = ord(char)
    return (0x1D400 <= code <= 0x1D7FF or 0xFF01 <= code <= 0xFF5E
            or 0x24B6 <= code <= 0x24E9 or 0x1F130 <= code <= 0x1F189)


def is_emoji(char):
    code = ord(char)
    return 0x1F300 <= code <= 0x1FAFF or 0x2600 <= code <= 0x27BF or 0x1F000 <= code <= 0x1F2FF


def phrase_hits(pattern, text):
    return sorted({match.group(0).strip() for match in pattern.finditer(text)})


def last_content_line(lines):
    for line in reversed(lines):
        if line.strip() and not is_hashtag_line(line):
            return line.strip()
    return ""


def ends_with_question(line):
    trimmed = TRAILING_DECOR_RE.sub("", "".join(c for c in line if not is_emoji(c)))
    return trimmed.endswith(("?", "؟"))


def count_numbers(text):
    return len(NUMBER_RE.findall(LIST_MARKER_RE.sub("", text)))


# ---------- measure and judge ----------

def measure(text, forced_direction="auto"):
    lines = text.split("\n")
    paras = paragraphs(text)
    hook = hook_metrics(lines)
    direction = post_direction(text, forced_direction)
    closing = last_content_line(lines)
    return {
        "chars": len(text),
        "chars_utf16": len(text.encode("utf-16-le")) // 2,
        "words": len(text.split()),
        "lines": len(lines),
        "paragraphs": len(paras),
        "direction": direction,
        "hook": hook,
        "mobile_visible": mobile_visible(lines),
        "desktop_visible": text[:DESKTOP_FOLD_CHARS],
        "long_paragraphs": long_paragraphs(paras),
        "hashtags": HASHTAG_RE.findall(text),
        "urls": URL_RE.findall(text),
        "mentions": MENTION_RE.findall(text),
        "numbers": count_numbers(text),
        "emoji": sum(1 for c in text if is_emoji(c)),
        "emoji_in_hook": sum(1 for c in hook["line1"] + hook["line2"] if is_emoji(c)),
        "fake_styled_chars": sum(1 for c in text if is_fake_styled(c)),
        "bait_phrases": phrase_hits(BAIT_RE, text),
        "generic_openers": phrase_hits(GENERIC_OPENER_RE, hook["line1"] + "\n" + hook["line2"]),
        "closing_line": closing,
        "ends_with_question": ends_with_question(closing),
        "direction_breaks": direction_breaks(lines, direction),
    }


def length_check(m):
    chars = max(m["chars"], m["chars_utf16"])
    low, high = LENGTH_BAND
    if chars > POST_LIMIT_CHARS:
        return "BLOCK", f"{chars} chars - over LinkedIn's {POST_LIMIT_CHARS} limit"
    if chars < SHORT_POST_CHARS:
        return "WARN", f"{chars} chars - under {SHORT_POST_CHARS}, the weakest group in the data (fine for a carousel caption)"
    if not low <= chars <= high:
        return "WARN", f"{chars} chars - outside the {low}-{high} group that did best (a direction, not a rule)"
    return "OK", f"{chars} chars - inside the {low}-{high} group that did best"


def checks(m):
    hook = m["hook"]
    breaks = [b for b in m["direction_breaks"] if not b["hashtags_only"]]
    tags = len(m["hashtags"])
    return [
        length_check(m),
        ("OK" if hook["line1_chars"] <= HOOK_IDEAL_CHARS else "WARN",
         f"line 1 is {hook['line1_chars']} chars (the 0-{HOOK_IDEAL_CHARS} group did best; a direction, not a rule)"),
        ("OK" if hook["lines_1_2_chars"] <= MOBILE_FOLD_CHARS else "FIX",
         f"lines 1+2 are {hook['lines_1_2_chars']} chars (mobile fold ~{MOBILE_FOLD_CHARS})"),
        ("FIX" if hook["blank_between"] else "OK",
         "blank line between line 1 and line 2 (costs a visible line)" if hook["blank_between"] else "no blank line between line 1 and line 2"),
        ("FIX" if m["generic_openers"] else "OK",
         "generic opener: " + ", ".join(m["generic_openers"]) if m["generic_openers"] else "no generic opener"),
        ("BLOCK" if m["bait_phrases"] else "OK",
         "possible engagement bait (confirm in context): " + ", ".join(m["bait_phrases"]) if m["bait_phrases"] else "no engagement-bait phrases"),
        ("WARN" if m["long_paragraphs"] else "OK",
         f"{len(m['long_paragraphs'])} long paragraph(s)" if m["long_paragraphs"] else "paragraphs are short"),
        ("OK" if tags <= MAX_HASHTAGS else "WARN", f"{tags} hashtag(s) (0-{MAX_HASHTAGS} recommended; no proven reach effect)"),
        ("WARN" if m["urls"] else "OK",
         f"{len(m['urls'])} external link(s) - check the preview card and the account type" if m["urls"] else "no external links"),
        ("WARN" if m["fake_styled_chars"] else "OK",
         f"{m['fake_styled_chars']} Unicode-styled chars - screen readers spell them out, search misses them"
         if m["fake_styled_chars"] else "no Unicode bold/italic"),
        ("WARN" if m["emoji"] > MAX_EMOJI or m["emoji_in_hook"] > 1 else "OK",
         f"{m['emoji']} emoji ({m['emoji_in_hook']} in lines 1-2)"),
        ("OK" if m["ends_with_question"] else "WARN",
         "closes with a question - judge how specific it is" if m["ends_with_question"] else "no closing question (small effect in the data)"),
        ("WARN" if breaks else "OK",
         f"{len(breaks)} text line(s) start with a Latin letter in an RTL post" if breaks else f"line direction OK ({m['direction']})"),
        ("OK" if m["numbers"] else "WARN",
         f"{m['numbers']} number(s) in the text (list markers excluded)" if m["numbers"] else "no specific numbers"),
    ]


def render(m):
    out = ["LinkedIn post check (estimates)", "=" * 32,
           f"chars {m['chars']} (UTF-16 {m['chars_utf16']}), words {m['words']}, paragraphs {m['paragraphs']}, "
           f"direction {m['direction']}, mentions {len(m['mentions'])}", ""]
    out.extend(f"[{status:5}] {message}" for status, message in checks(m))
    out += ["", "Visible above 'see more' on mobile (approx.):"]
    out.extend("  | " + line for line in m["mobile_visible"].split("\n"))
    if m["long_paragraphs"]:
        out += ["", "Long paragraphs:"]
        out.extend(f"  #{p['index']}: {p['chars']} chars, ~{p['sentences']} sentences - {p['start']}..." for p in m["long_paragraphs"])
    breaks = [b for b in m["direction_breaks"] if not b["hashtags_only"]]
    if breaks:
        out += ["", "Lines that may align left in an RTL post:"]
        out.extend(f"  line {b['line']}: {b['text']}" for b in breaks)
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description="Measure a LinkedIn post draft.")
    parser.add_argument("path", help="text file with the post, or - for stdin")
    parser.add_argument("--json", action="store_true", help="print JSON instead of a report")
    parser.add_argument("--lang", choices=("auto", "rtl", "ltr"), default="auto", help="force the post direction")
    args = parser.parse_args()
    try:
        metrics = measure(load_text(args.path), args.lang)
    except InputError as error:
        print(f"error: {error}", file=sys.stderr)
        return 2
    if args.json:
        metrics["checks"] = [{"status": s, "message": msg} for s, msg in checks(metrics)]
        print(json.dumps(metrics, ensure_ascii=False, indent=2))
    else:
        print(render(metrics))
    return 0


if __name__ == "__main__":
    sys.exit(main())

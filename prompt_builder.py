"""Turns the Prompt tab's guided form into the instruction text sent to Gemini. No GUI code."""
from __future__ import annotations

import re

BUILTIN_PREFIX = "Built-in: "
SEPARATORS = ["–", "-", "|"]

DEFAULT_FORM = {
    "show": "",  # channel / show name (optional)
    "description": "",  # one-line description of the show (optional)
    "find": "",  # what counts as a segment worth listing (required)
    "ignore": "",  # what to skip (optional)
    "min_minutes": "4",  # minimum segment length
    "name_on": True,
    "detail_on": False,
    "detail_label": "Topic",
    "detail_examples": "",
    "length_on": True,
    "summary_on": True,
    "separator": "–",
    "header": "Timestamps:",  # blank = no header line
    "blank_between": True,
    "trailing_period": False,
    "chapters": True,  # add a 00:00 first line so YouTube makes chapters from a description
    "chapter_intro": "Intro",
    "known_names": "",  # names and handles that may come up, as spelling hints ("Jon (host), Hospital Sushi")
    "intro_summary": False,  # the 00:00 line also says what the intro is about ("00:00 – Intro – Topics ...")
}

INTRO_SUMMARY_CHARS = 150


def known_names(text: str) -> list[tuple[str, str]]:
    """The Known names box ("Jon (host), Ardiberen (chatter)", or one per line) -> [(name, note)]. Commas inside
    brackets stay in the note."""
    out, buf, depth = [], "", 0
    for ch in (text or "") + ",":
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth = max(0, depth - 1)
        if ch in ",;\n" and depth == 0:
            item = " ".join(buf.split())
            buf = ""
            if not item:
                continue
            m = re.match(r"^(.*?)\s*[(\[](.*)[)\]]\s*$", item)
            name, note = (m.group(1).strip(), m.group(2).strip()) if m else (item, "")
            if name and name.lower() not in {n.lower() for n, _ in out}:
                out.append((name, note))
            continue
        buf += ch
    return out[:80]


def names_hint(text: str) -> str:
    """Spelling hints for the AI from the Known names box, or "" if it's empty."""
    names = known_names(text)
    if not names:
        return ""
    return "\n".join(["NAMES THAT MAY COME UP: when a name you hear sounds like one of these, spell it this way "
                      "(the note in brackets says who it is). These are only spellings: don't add anyone who isn't "
                      "in the transcript, and two people with names that sound alike can still be different "
                      "people."] + [f"- {n}" + (f" ({note})" if note else "") for n, note in names])


def whisper_hotwords(text: str) -> str:
    """The Known names as Whisper hints: just the names, comma-separated."""
    return ", ".join(n for n, _ in known_names(text))


def intro_summary_on(form: dict) -> bool:
    f = normalize_form(form)
    return bool(f["chapters"] and f["intro_summary"])


def intro_rule(form: dict | None = None) -> str:
    """What the AI is told about the 00:00 line's summary (the main prompt, the helper and the AI chat text)."""
    return ("the hosts' opening, from the start until the first entry: the topics, announcements and plans for "
            f"the show they talk about, in up to about {INTRO_SUMMARY_CHARS} characters. Leave out waiting for "
            "the stream to start, audio checks and greetings. Always write one, even for a short intro.")


def intro_line(form: dict, summary: str = "") -> str:
    """The 00:00 chapter line, with the intro's summary when there is one."""
    f = normalize_form(form)
    sep = f" {f['separator']} "
    line = f"00:00{sep}{f['chapter_intro'].strip() or 'Intro'}"
    summary = " ".join(str(summary or "").split()).strip(" .")
    return line + (sep + summary[0].upper() + summary[1:] if summary else "")


def add_intro_summary(text: str, form: dict, summary: str) -> str:
    """Give a result's plain 00:00 line (no summary yet) this summary. Anything else is left as it is."""
    f = normalize_form(form)
    plain = re.compile(r"^00:00(?::00)?\s*" + re.escape(f["separator"]) + r"\s*"
                       + re.escape(f["chapter_intro"].strip() or "Intro") + r"\s*$")
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if plain.match(line.strip()):
            lines[i] = intro_line(f, summary)
            return "\n".join(lines) + ("\n" if text.endswith("\n") else "")
    return text

# Extra calls (Run page switch): a second, separate search for long conversations that aren't what "find" asks for,
# e.g. a friendly caller the host kept on for a long time. The main search and its instructions are unchanged.
EXTRA_FIND = "a caller or guest has a conversation with the host"
EXTRA_IGNORE = "the host and moderators while no caller or guest is on, plus intros, ads and sponsor reads"

BUILTIN_PRESETS: dict[str, dict] = {
    "Debate call-in show (callers who disagree with the host)": {
        "find": "a caller or guest argues against the host's position (for example religious callers debating an "
                "atheist host: Christians, Catholics, Muslims, theists, and so on)",
        "ignore": "the host, moderators, and callers who agree with the host",
        "min_minutes": "4",
        "detail_on": True,
        "detail_label": "Stance",
        "detail_examples": "e.g. Christian, Catholic, Muslim, theist",
        "trailing_period": True,
    },
    "Call-in show (every caller)": {
        "find": "a viewer calls in or joins the stream to talk with the host",
        "ignore": "the host and moderators while no caller is on, plus intros, ads and sponsor reads",
        "min_minutes": "3",
        "detail_on": True,
        "detail_label": "Topic",
        "detail_examples": "a few words on what they talk about",
    },
    "Interviews / guest segments": {
        "find": "the host interviews or has an extended conversation with a guest",
        "ignore": "intros, ads, sponsor reads and chat reading",
        "min_minutes": "5",
        "detail_on": True,
        "detail_label": "Topic",
        "detail_examples": "a few words on what they discuss",
        "summary_on": True,
    },
    "Viewer questions / Q&A": {
        "find": "the host reads and answers a question from a viewer, the chat, or a donation message",
        "ignore": "the host talking about other things between questions",
        "min_minutes": "1",
        "detail_on": True,
        "detail_label": "Question",
        "detail_examples": "a short paraphrase of the question",
    },
    "Blank (start from scratch)": {},
}


def normalize_form(d: dict | None) -> dict:
    out = dict(DEFAULT_FORM)
    for k, v in (d or {}).items():
        if k in DEFAULT_FORM:
            out[k] = v
    return out


def builtin_form(name: str) -> dict:
    return normalize_form(BUILTIN_PRESETS[name])


def _min(form: dict) -> float:
    try:
        return float(str(form.get("min_minutes", "0")).strip() or 0)
    except ValueError:
        return 0.0


def validate_form(form: dict) -> list[str]:
    errs = []
    if not str(form.get("find", "")).strip():
        errs.append("Fill in 'What should it find?' on the Prompt tab.")
    if not form.get("name_on") and not form.get("detail_on") and not form.get("length_on") and not form.get("summary_on"):
        pass  # start time alone is still a valid output
    try:
        if float(str(form.get("min_minutes", "0")).strip() or 0) < 0:
            errs.append("Minimum length can't be negative.")
    except ValueError:
        errs.append("Minimum length must be a number.")
    return errs


def extra_form(form: dict, minutes: float) -> dict:
    """The form for the extra-calls search: every long conversation, with the same name and summary columns."""
    f = normalize_form(form)
    f.update(find=EXTRA_FIND, ignore=EXTRA_IGNORE, min_minutes=f"{minutes:g}", detail_on=False, intro_summary=False)
    return f


# ---------------------------------------------------------------- host segments (Run page switch)
# A separate search for what the hosts do on their own (monologues, announcements, the end-of-show wrap-up) and for
# results announced on the show (bingo winners, best and worst callers). The main search is unchanged.

HOST_KINDS = [
    "a prepared monologue, rant or argument on a topic",
    "an announcement about the show or channel (schedule changes, events, upcoming debates or guests, new projects)",
    "a reaction to news or a clip",
    "a serious personal or community update",
    "the end-of-show wrap-up (looking back on the show, its callers and its results)",
]
HOST_SKIP = ("Do NOT list: the hosts talking about the caller who just left (commentary after a call), tech problems, "
             "audio checks and setup, waiting for or screening callers, reading chat or super chats and thanking "
             "donors, ads and sponsor reads, small talk and banter between calls, intros and sign-offs.")
HOST_TYPES = "one or two words, e.g. Monologue, Announcement, News, Update, Wrap-up"


def build_host_prompt(form: dict) -> str:
    f = normalize_form(form)
    show, desc = f["show"].strip(), f["description"].strip()
    who = f'the YouTube channel "{show}"' if show else "a YouTube live stream"
    return "\n".join([
        f"You are an expert transcript analyzer for {who}" + (f" ({desc.rstrip('.')})." if desc else "."),
        "Each transcript line is [HH:MM:SS] followed by what was said from that time on. Speakers are not labeled, "
        "so work out who is talking from context.",
        "",
        "Find two things.",
        "",
        "1. HOST SEGMENTS: stretches of at least {min_minutes} minutes where one of the hosts talks on their own, "
        "with no caller or guest on, about something that stands on its own:",
        *[f"- {x}" for x in HOST_KINDS],
        HOST_SKIP,
        "For each: start (HH:MM:SS, when it begins), end (HH:MM:SS, when the host moves on to something else or a "
        f"caller joins), host (the host's name if it's said, else empty), type ({HOST_TYPES}), summary (a few words "
        "naming the topics, without \"the host talks about\").",
        "",
        "2. RESULTS ANNOUNCED ON THE SHOW, only if they really happen (usually near the end):",
        "- bingo: the winners of the show's bingo game, in order: the winner, then 2nd place, then 3rd place (as "
        "many as are named)",
        "- best: the best callers of the show (for example from the host's scoring), best first",
        "- worst: the worst callers of the show, worst first",
        "For each: time (HH:MM:SS, when it's announced), kind (bingo, best or worst), names (as said; viewer "
        "handles as close as you can).",
        "",
        "Rules: use timestamps that appear in the transcript, in time order. Never split one segment into several. "
        "Answer only with JSON (empty lists if nothing qualifies).",
    ]) + "\n"


AWARD_EMOJI = ("🏆", "⭐", "💀")


def render_award(form: dict, start: int, kind: str, names: list[str]) -> str:
    """A results line: the bingo winner (with 2nd and 3rd place), or the best or worst callers."""
    f = normalize_form(form)
    sep = f" {f['separator']} "
    ts = f"{start // 3600:02d}:{start % 3600 // 60:02d}:{start % 60:02d}"
    if kind == "bingo":
        parts = [f"🏆 BINGO WINNER: {names[0]} 🏆"]
        parts += [f"{place} place: {n}" for place, n in zip(("2nd", "3rd"), names[1:3])]
    else:
        word = "Best" if kind == "best" else "Worst"
        icon = "⭐" if kind == "best" else "💀"
        parts = [f"{icon} {word} caller{'s' if len(names) > 1 else ''}: {', '.join(names)}"]
    return ts + sep + sep.join(parts)


# ---------------------------------------------------------------- AI chat (copy and paste): the extra steps in words
# With Gemini, extra calls and host segments are separate searches whose answers the app puts into the list. A chat
# gets them as more instructions in the same text and writes one list, laid out the way the app would lay it out.

def _pattern(line: str) -> str:
    """An example line made by the app -> the same line as a pattern ("HH:MM:SS", "~X minutes")."""
    return re.sub(r"^00:00:00", "HH:MM:SS", line).replace("~10 minutes", "~X minutes")


def build_chat_extras(form: dict, extra_minutes: float = 0, extra_tag: str = "", host_minutes: float = 0) -> str:
    """Instructions for the extra steps that are on (minutes > 0), to follow the main instructions in a text for an
    AI chat. Empty if none are on."""
    f = normalize_form(form)
    parts = []
    if extra_minutes > 0:
        row = render_row(f, {"start": 0, "end": 600, "name": "Name", "summary": "One-line summary"},
                         tag=extra_tag or "Non-debate")
        parts += [
            f"EXTRA CALLS: also list every other conversation of at least {extra_minutes:g} minutes where a caller or "
            "guest talks with the host and that isn't an entry already, even if it isn't what the task above asks "
            "for (for example a friendly caller the host kept on for a long time). Lay each one out like this, "
            "with the label exactly as shown:",
            _pattern(row),
            "",
        ]
    if host_minutes > 0:
        row = render_row(f, {"start": 0, "end": 600, "name": "Host name", "summary": "Topics"}, tag="Type")
        bingo = render_award(f, 0, "bingo", ["Name", "Name", "Name"])
        best = render_award(f, 0, "best", ["Name", "Name"])
        worst = render_award(f, 0, "worst", ["Name", "Name"])
        parts += [
            f"HOST SEGMENTS: also list stretches of at least {host_minutes:g} minutes where one of the hosts talks on "
            "their own, with no caller or guest on, about something that stands on its own:",
            *[f"- {x}" for x in HOST_KINDS],
            HOST_SKIP,
            "Lay each one out like this (Type is " + HOST_TYPES + "; Topics is a few words naming the topics; the "
            "length runs until the host moves on to something else or a caller joins):",
            _pattern(row),
            "",
            "RESULTS ANNOUNCED ON THE SHOW: only if they really happen (usually near the end), each on its own line at "
            "the time it's announced, names as said (viewer handles as close as you can), in order. These lines are "
            "moments, not segments: a segment they fall inside (such as the wrap-up) keeps its full length:",
            *[_pattern(x) for x in (bingo, best, worst)],
            "",
        ]
    if not parts:
        return ""
    if host_minutes > 0 and intro_summary_on(f):
        parts += ["Host segments that start before the first caller or guest entry are part of the intro: don't "
                  "list them on their own lines; put their topics in the 00:00 line's summary instead.", ""]
    return "\n".join(["EXTRA STEPS (do these too, in the same answer)", "", *parts,
                      "These extra lines have their own minimum lengths (above), not the one in the task. Put "
                      "everything in one list in time order, in the output format above."]) + "\n"


def build_prompt(form: dict) -> str:
    f = normalize_form(form)
    show, desc = f["show"].strip(), f["description"].strip()
    sep = f" {f['separator']} "
    use_min = _min(f) > 0

    who = f'the YouTube channel "{show}"' if show else "a YouTube live stream"
    first = f"You are an expert transcript analyzer for {who}"
    first += f" ({desc.rstrip('.')})." if desc else "."

    lines = [
        first,
        "Each transcript line is [HH:MM:SS] followed by what was said from that time on. "
        "Speakers are not labeled, so work out who is talking from context.",
        "",
        "Task:",
    ]
    n = 1
    lines.append(f"{n}. Identify EVERY segment where {f['find'].strip().rstrip('.')}.")
    n += 1
    if f["ignore"].strip():
        lines.append(f"{n}. IGNORE {f['ignore'].strip().rstrip('.')}.")
        n += 1
    if use_min:
        lines.append(f"{n}. EXCLUDE any segment lasting LESS THAN {{min_minutes}} minutes.")
        n += 1
    lines.append(f"{n}. For each qualifying segment, output:")
    fields = ["Start timestamp (HH:MM:SS)"]
    row = ["HH:MM:SS"]
    if f["name_on"]:
        fields.append("Name (or handle/identifier)")
        row.append("Name")
    if f["detail_on"]:
        label = f["detail_label"].strip() or "Detail"
        ex = f["detail_examples"].strip()
        fields.append(f"{label}" + (f" ({ex})" if ex else ""))
        row.append(label)
    if f["length_on"]:
        fields.append("Approximate length (~X minutes)")
        row.append("Length: ~X minutes")
    if f["summary_on"]:
        fields.append("One-line summary")
        row.append("One-line summary")
    lines += [f"   - {x}" for x in fields]

    header = f["header"].strip()
    lines += ["", "Output format required:"]
    if header:
        lines += [header, ""]
    intro = f["chapter_intro"].strip() or "Intro"
    with_summary = intro_summary_on(f)
    if f["chapters"]:
        lines.append(f"00:00{sep}{intro}" + (f"{sep}Intro summary" if with_summary else ""))
        if f["blank_between"]:
            lines.append("")
    lines.append(sep.join(row))
    lines.append("")
    lines.append("(blank line between each entry)" if f["blank_between"] else "(one entry per line, no blank lines)")
    if f["trailing_period"]:
        lines += ["", "At the very end (two blank lines after the final entry), place a single period ('.')."]

    lines += ["", "Rules:"]
    lines.append("- List entries in time order, earliest first.")
    if f["length_on"]:
        lines.append("- A segment's length runs from when the person is introduced or joins until they leave; it "
                     "doesn't include the hosts' talk afterwards or run up to the next segment.")
        lines.append("- Entries never overlap. If someone stays on (for example on a panel) after the next person is "
                     "brought on, their length ends where the next entry starts; don't give one entry for their "
                     "whole time on the stream.")
    lines.append("- One continuous conversation with a person is one entry, even if the hosts talk in between.")
    if with_summary:
        lines.append(f'- The very first entry must be the line "00:00{sep}{intro}{sep}" followed by a summary of '
                     + intro_rule(f) + " Every timestamp must be at least 10 seconds after the previous one.")
    elif f["chapters"]:
        lines.append(f'- The very first entry must be the line "00:00{sep}{intro}" exactly, even if nothing '
                     "qualifies until later. Every timestamp must be at least 10 seconds after the previous one.")
    if use_min:
        lines.append("- Exclude segments under {min_minutes} minutes.")
    start = f' starting with "{header}"' if header else ""
    if f["trailing_period"]:
        lines.append(f"- Output ONLY the formatted text{start} and ending with the period.")
    else:
        lines.append(f"- Output ONLY the formatted text{start}, with no other commentary.")
    lines.append("- If there are no qualifying segments, output only: No qualifying segments found.")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- the Flash-Lite helper's "data" prompt
# For less capable models the app asks for the segments as data (start, end, name, ...) instead of finished text,
# then does the arithmetic and layout itself (core.tidy_segments + render_segments below), so lengths are exact and
# one call can't come out as several entries.

def build_data_prompt(form: dict) -> str:
    f = normalize_form(form)
    show, desc = f["show"].strip(), f["description"].strip()
    who = f'the YouTube channel "{show}"' if show else "a YouTube live stream"
    lines = [f"You are an expert transcript analyzer for {who}" + (f" ({desc.rstrip('.')})." if desc else "."),
             "Each transcript line is [HH:MM:SS] followed by what was said from that time on. Speakers are not "
             "labeled, so work out who is talking from context.",
             "",
             f"Find EVERY segment where {f['find'].strip().rstrip('.')}."]
    if f["ignore"].strip():
        lines.append(f"IGNORE {f['ignore'].strip().rstrip('.')}.")
    lines += [
        "",
        "For each segment return:",
        "- start: when it begins (HH:MM:SS), i.e. when the person is introduced or joins.",
        "- end: when it ends (HH:MM:SS), i.e. when that person leaves, hangs up or the conversation with them "
        "clearly ends. Do NOT include the hosts' talk after they leave, and do not use the next segment's start. "
        "If they stay on (for example on a panel) after the next person is brought on, end it where that "
        "person's segment starts: segments never overlap.",
        "- name: the person's name or handle as said in the stream (empty if never said).",
    ]
    if f["detail_on"]:
        label = f["detail_label"].strip() or "Detail"
        ex = f["detail_examples"].strip()
        lines.append(f"- detail: {label}" + (f" ({ex})" if ex else "") + ".")
    if f["summary_on"]:
        lines.append("- summary: one short sentence on what happens in the segment.")
    lines += [
        "",
        "Rules:",
        "- One continuous conversation with a person is ONE segment, even if the hosts talk in between. Never "
        "split one call or guest into several entries.",
        "- Only list segments lasting at least {min_minutes} minutes." if _min(f) > 0 else
        "- List segments of any length.",
        "- Use timestamps that appear in the transcript, in time order.",
        '- Answer only with JSON: {"segments": [...]} (an empty list if nothing qualifies).',
    ]
    if intro_summary_on(f):
        lines[-1] = ('- Answer only with JSON: {"intro": "...", "segments": [...]} (an empty list if nothing '
                     "qualifies).")
        lines.insert(lines.index("Rules:") - 1, '- Also return "intro": a summary of ' + intro_rule(f))
    return "\n".join(lines) + "\n"


CHECK_PROMPT = ("You are checking a DRAFT list of segments that another assistant made from this transcript. Compare "
                "it carefully with the transcript and return the corrected, complete list in the same JSON format: "
                "fix start and end times (start = when the person is introduced or joins, end = when they leave), "
                "merge entries that are really one continuous conversation, remove entries that don't match what "
                "should be found, add any qualifying segments the draft missed, and correct names to how they're "
                "said in the transcript.")


def render_row(form: dict, seg: dict, tag: str = "") -> str:
    """One entry line. tag: a label for an extra call, in the detail column (or after the name without one)."""
    f = normalize_form(form)
    t = int(seg["start"])
    row = [f"{t // 3600:02d}:{t % 3600 // 60:02d}:{t % 60:02d}"]
    if f["name_on"]:
        row.append(seg.get("name") or "Unknown")
    if tag:
        row.append(tag)
    elif f["detail_on"] and seg.get("detail"):
        row.append(seg["detail"])
    if f["length_on"] and seg.get("end") is not None:
        row.append(f"Length: ~{max(1, round((seg['end'] - seg['start']) / 60))} minutes")
    if f["summary_on"] and seg.get("summary"):
        row.append(seg["summary"])
    return f" {f['separator']} ".join(x.strip() for x in row)


def insert_entries(text: str, form: dict, rows: list[tuple[int, str]]) -> str:
    """Put extra entry lines [(start seconds, line)] into a finished result, each in time order among the
    existing entries, with the result's own spacing. A result with no entries gets a fresh list."""
    import re

    f = normalize_form(form)
    ts = re.compile(r"((?:\d{1,2}:)?\d{1,2}:\d{2})(?![\d:])")
    lines = text.rstrip("\n").splitlines()
    entries = []
    for i, line in enumerate(lines):
        m = ts.match(line.strip())
        if m:
            p = [int(x) for x in m.group(1).split(":")]
            while len(p) < 3:
                p.insert(0, 0)
            entries.append((p[0] * 3600 + p[1] * 60 + p[2], i))
    if not rows:
        return text
    if not entries:  # e.g. "No qualifying segments found." from the main search
        segs = [{"start": t, "_line": line} for t, line in rows]
        gap = "\n\n" if f["blank_between"] else "\n"
        body = [f"00:00 {f['separator']} {f['chapter_intro'].strip() or 'Intro'}"] if f["chapters"] else []
        body += [x["_line"] for x in sorted(segs, key=lambda x: x["start"])]
        header = f["header"].strip()
        out = (header + "\n\n" if header else "") + gap.join(body) + "\n"
        return out + ("\n\n.\n" if f["trailing_period"] else "")
    for t, line in sorted(rows, key=lambda r: r[0]):
        later = [i for start, i in entries if start > t]
        if later:
            at = min(later)
            new, own = ([line, ""] if f["blank_between"] else [line]), at
        else:
            at = max(i for _s, i in entries) + 1
            new = ["", line] if f["blank_between"] else [line]
            own = at + len(new) - 1
        lines[at:at] = new
        entries = [(start, i + len(new) if i >= at else i) for start, i in entries] + [(t, own)]
    return "\n".join(lines) + "\n"


def end_block_heading(tag: str) -> str:
    return f"{tag.strip() or 'Non-debate'} calls:"


def end_block_note(tag: str) -> str:
    return f"({tag.strip() or 'Non-debate'} calls are listed at the bottom.)"


def group_tagged_at_end(text: str, form: dict, tag: str) -> str:
    """Move the entries labelled with this tag (the extra calls) out of the time-ordered list into their own block
    at the end, under "<tag> calls:", and add a note under the title line that they're there. The rest keeps its
    order and spacing; a closing period stays last. Text without such entries, or already grouped, is unchanged."""
    f = normalize_form(form)
    tag = tag.strip() or "Non-debate"
    sep = f" {f['separator']} "
    heading, note = end_block_heading(tag), end_block_note(tag)
    lines = text.rstrip("\n").splitlines()
    if any(x.strip() == heading for x in lines):
        return text
    ts = re.compile(r"^(?:\d{1,2}:)?\d{1,2}:\d{2}(?![\d:])")
    moved = [i for i, x in enumerate(lines) if ts.match(x.strip()) and sep + tag + sep in x]
    if not moved:
        return text
    block = [lines[i].strip() for i in moved]
    drop = set(moved)
    for i in moved:  # the blank line that separated each moved entry from the one before it
        if i > 0 and not lines[i - 1].strip() and i - 1 not in drop:
            drop.add(i - 1)
    keep = [x for i, x in enumerate(lines) if i not in drop]
    while keep and not keep[-1].strip():
        keep.pop()
    tail = []
    if keep and keep[-1].strip() == ".":  # the closing period goes after the new block
        keep.pop()
        while keep and not keep[-1].strip():
            keep.pop()
        tail = ["", "", "."]
    gap = [""] if f["blank_between"] else []
    out = keep + ["", heading, ""]
    for j, line in enumerate(block):
        out += ([*gap, line] if j else [line])
    out += tail
    header = f["header"].strip()
    if header and out and out[0].strip() == header:
        out.insert(1, note)
    else:
        out[0:0] = [note, ""]
    return "\n".join(out) + "\n"


def render_segments(form: dict, segments: list[dict], intro: str = "") -> str:
    """Write tidied segments [{start, end, name, detail, summary}] (seconds) in the format chosen on the Prompt
    page, the same layout build_prompt() asks the AI for. intro: the 00:00 line's summary, if it has one."""
    f = normalize_form(form)
    gap = "\n\n" if f["blank_between"] else "\n"
    if not segments:
        return "No qualifying segments found.\n"
    entries = []
    if f["chapters"]:
        entries.append(intro_line(f, intro if intro_summary_on(f) else ""))
    for seg in segments:
        entries.append(render_row(f, seg))
    out = ""
    header = f["header"].strip()
    if header:
        out += header + "\n\n"
    out += gap.join(entries) + "\n"
    if f["trailing_period"]:
        out += "\n\n.\n"
    return out

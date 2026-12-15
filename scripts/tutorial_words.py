"""Prepare English speech and map speech boundaries to the original display tokens."""
import calendar
from datetime import date
import re


NUMBER = re.compile(
    r"\d{4}-\d\d-\d\d|(?:[A-Za-z]+-)*[A-Za-z]+-?\d+(?:-[A-Za-z0-9]+)*|"
    r"[−-]?₱?\d+(?:,\d{3})*(?:\.\d+)?%?"
)


def pronounce(value):
    try:
        from num2words import num2words
    except ImportError as error:
        raise ValueError("Install num2words to narrate numbers in English.") from error

    def english(n, ordinal=False):
        return num2words(int(n), ordinal=ordinal, lang="en").replace(",", "").replace(
            " and ", " ").replace("-", " ")

    def digits(s):
        return " ".join(english(c) for c in s)

    if re.fullmatch(r"\d{4}-\d\d-\d\d", value):
        day = date.fromisoformat(value)
        return f"{calendar.month_name[day.month]} {english(day.day, True)} {english(day.year)}"
    if value[0].isalpha():
        return " ".join(english(c) if c.isdigit() else c.upper() for c in value if c != "-")
    sign = "negative " if value.startswith(("-", "−")) else ""
    whole, _, fraction = value.strip("-−₱%").replace(",", "").partition(".")
    words = digits(whole) if len(whole) > 1 and whole.startswith("0") else english(whole)
    if "₱" in value:
        if len(fraction) <= 2:
            words += " peso" if int(whole) == 1 else " pesos"
            cents = int(fraction.ljust(2, "0"))
            if cents:
                words += " and " + english(cents) + (" centavo" if cents == 1 else " centavos")
        else:
            words += " point " + digits(fraction) + " pesos"
    elif fraction:
        words += " point " + digits(fraction)
    return sign + words + (" percent" if value.endswith("%") else "")


def prepare(text):
    if re.search(r"\b\d{1,2}[-/]\d{1,2}[-/]\d{2,4}\b", text):
        raise ValueError("Write ambiguous dates in English or use YYYY-MM-DD.")
    display = re.sub(r"₱\s+(?=\d)", "₱", text).split()
    spoken = [NUMBER.sub(lambda m: pronounce(m[0]), token) for token in display]
    return display, spoken


def align(display, spoken, events):
    """Match lexical content across splits such as hyphenated words and spoken amounts."""
    def key(text):
        return "".join(c for c in text.casefold() if c.isalnum())

    result = []
    pos = 0
    prefix = ""
    for token, speech in zip(display, spoken):
        target = key(speech)
        if not target:
            if result:
                result[-1]["text"] += " " + token
            else:
                prefix += token + " "
            continue
        start = pos
        matched = ""
        while len(matched) < len(target) and pos < len(events):
            matched += key(events[pos]["text"])
            pos += 1
        if matched != target:
            raise ValueError(f"Cannot align speech at {token!r}. Spell out the speech and use --caption-map.")
        first, last = events[start], events[pos - 1]
        result.append(dict(text=prefix + token, start=first["offset"] / 1e7,
                           end=(last["offset"] + last["duration"]) / 1e7))
        prefix = ""
    if pos != len(events) or not result:
        raise ValueError("Missing or unmatched speech boundaries.")
    return result


def replace_phrases(words, replacements):
    # Retain the timing span of every phrase replaced by a display label.
    for old, new in replacements.items():
        text = " ".join(w["text"] for w in words)
        for match in reversed(list(re.finditer(re.escape(old), text, re.I))):
            left = right = 0
            offset = 0
            for i, word in enumerate(words):
                if offset <= match.start():
                    left, begin = i, offset
                right = offset + len(word["text"])
                if right >= match.end():
                    break
                offset = right + 1
            label = text[begin:match.start()] + new + text[match.end():right]
            words[left:i+1] = [dict(text=label, start=words[left]["start"], end=word["end"])]
    return words


def blocks(words):
    block = []
    for word in words:
        if block and (layout(block + [word]).count("\n") > 1 or
                      re.search(r'[.!?]["”)]?$', block[-1]["text"])):
            yield block
            block = []
        block.append(word)
    if block:
        yield block


def layout(block, active=None):
    lines = [""]
    width = 0
    for word in block:
        text = word["text"]
        if width and width + 1 + len(text) > 56:
            lines.append("")
            width = 0
        if active is not None:
            text = text.replace("\\", "\\\u200b").replace("{", r"\{").replace("}", r"\}")
            if word is active:
                text = r"{\1c&H00D7FF&}" + text + r"{\1c&HFFFFFF&}"
        lines[-1] += (" " if width else "") + text
        width += len(word["text"]) + bool(width)
    return "\n".join(lines)


ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,44,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,0,0,1,2,0,2,12,12,6,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def dialogue(start, end, text):
    def stamp(seconds):
        minutes, cs = divmod(round(seconds * 100), 6000)
        return f"{minutes//60}:{minutes%60:02}:{cs//100:02}.{cs%100:02}"

    if stamp(start) == stamp(end):
        return ""
    return f"Dialogue: 0,{stamp(start)},{stamp(end)},Default,,0,0,0,," + text.replace("\n", r"\N") + "\n"


def highlight(block, offset):
    cursor = block[0]["start"]
    for word in block:
        start = max(cursor, word["start"])
        if start > cursor:
            yield dialogue(offset + cursor, offset + start, layout(block, False))
        if word["end"] <= start:
            raise ValueError("Invalid or overlapping word timings.")
        cursor = word["end"]
        yield dialogue(offset + start, offset + cursor, layout(block, word))

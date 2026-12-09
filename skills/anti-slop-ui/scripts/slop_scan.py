#!/usr/bin/env python3
"""List UI slop candidates in HTML, CSS, JS and component files.

Usage:
    python3 slop_scan.py PATH [PATH ...] [--strict]

PATH is a file or a folder; folders are scanned recursively. Each hit is a
candidate to review: a brief that asks for glass blur or a terminal look
makes those hits correct. --strict exits with status 1 when
any candidate is found, for use in CI.

Standard library only. Tested on Python 3.9 to 3.14.
"""
import argparse
import bisect
import os
import re
import sys
from html.parser import HTMLParser

CATEGORIES = [
    "motion", "eyebrow", "leakage", "badge", "palette",
    "cards", "emoji", "copy", "second-order", "evidence",
]

HTML_EXTS = {".html", ".htm", ".vue", ".svelte", ".astro"}
CODE_EXTS = {".css", ".scss", ".sass", ".less", ".js", ".mjs", ".ts", ".jsx", ".tsx"}
SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", "out", "vendor", "coverage", ".cache"}

I = re.IGNORECASE

# Rules applied to every raw line of every file: CSS, class names, scripts.
CODE_RULES = [
    ("motion", re.compile(r"backdrop-filter\s*:[^;]*blur|\bbackdrop-blur(?:-\w+)?\b", I),
     "glass blur"),
    ("motion", re.compile(r"(?<![-\w])filter\s*:\s*blur\(\s*(?:[2-9]\d|\d{3,})px|\bblur-(?:2xl|3xl)\b", I),
     "large blur, usually a background orb"),
    ("motion", re.compile(r"\bparallax\b|background-attachment\s*:\s*fixed", I),
     "parallax"),
    ("motion", re.compile(r"addEventListener\(\s*['\"]scroll['\"]", I),
     "scroll listener: check it does not move decoration"),
    ("motion", re.compile(r"\bdata-aos\b|\bdata-scroll-reveal\b", I),
     "content that fades in on scroll"),
    ("motion", re.compile(r"@property\s+--[\w-]*(?:angle|rotat|deg)|conic-gradient\(\s*from\s+var\(", I),
     "rotating gradient border"),
    ("motion", re.compile(r"(?:box|text)-shadow\s*:[^;]*(?<![\d.])0\s+0\s+(?:[3-9]\d|\d{3,})px", I),
     "glow shadow"),
    ("badge", re.compile(r"@keyframes\s+(?:pulse|ping|blink|breathe|radar|glow)\b"
                         r"|animation(?:-name)?\s*:[^;]*\b(?:pulse|ping|blink|breathe|radar)\b"
                         r"|\banimate-(?:pulse|ping)\b", I),
     "pulsing or blinking animation: only for a process that is running"),
    ("palette", re.compile(r"#(?:6366f1|8b5cf6|7c3aed|a855f7|4f46e5|818cf8|a78bfa|6d28d9|9333ea"
                           r"|c084fc|4338ca|5b21b6|7e22ce|d946ef|c026d3)\b", I),
     "default indigo or violet"),
    ("palette", re.compile(r"rgba?\(\s*(?:99\s*,\s*102\s*,\s*241|139\s*,\s*92\s*,\s*246"
                           r"|124\s*,\s*58\s*,\s*237|168\s*,\s*85\s*,\s*247)\b", I),
     "default indigo or violet"),
    ("palette", re.compile(r"\b(?:bg|from|via|to|text|border|ring|shadow|fill|stroke|outline|decoration)"
                           r"-(?:indigo|violet|purple|fuchsia)-\d{2,3}\b|--(?:indigo|violet|purple)\b", I),
     "default indigo or violet"),
    ("palette", re.compile(r"linear-gradient\(\s*1[2-4]\ddeg|\bbg-gradient-to-(?:br|bl|tr|tl)\b", I),
     "diagonal gradient"),
    ("palette", re.compile(r"background-clip\s*:\s*text|\bbg-clip-text\b", I),
     "gradient text"),
    ("cards", re.compile(r"repeat\(\s*auto-(?:fit|fill)\s*,\s*minmax\(\s*(?:1[6-9]\d|[2-3]\d\d)px", I),
     "auto-fit grid of equal cards"),
    ("eyebrow", re.compile(r"class(?:Name)?=\"[^\"]*\b(?:eyebrow|kicker|overline|pretitle|supertitle)\b", I),
     "eyebrow class"),
    ("second-order", re.compile(r"--(?:terracotta|clay|sage|oat(?:meal)?|cream|parchment|linen)\s*:", I),
     "cream, clay or sage palette token"),
    ("evidence", re.compile(r"class(?:Name)?=\"[^\"]*\b(?:testimonials?|logo-?(?:wall|cloud|strip|grid|row|bar)"
                            r"|customer-logos|social-proof|trusted-by)\b", I),
     "social proof block: real logos and quotes only, or placeholders"),
]

FONT_LINE = re.compile(r"font|family|--[\w-]*(?:mono|serif|sans|display|heading|body)\b", I)
SERIF_FONTS = re.compile(r"\b(?:Fraunces|Playfair(?:\s+Display)?|Cormorant(?:\s+Garamond)?|Instrument\s+Serif"
                         r"|DM\s+Serif(?:\s+Display)?)\b", I)
MONO_FONTS = re.compile(r"\b(?:JetBrains\s+Mono|IBM\s+Plex\s+Mono|Space\s+Mono|DM\s+Mono)\b", I)
HEX = re.compile(r"#([0-9a-f]{6}|[0-9a-f]{3})\b", I)
BACKGROUND_LINE = re.compile(r"background|--[\w-]*(?:bg|paper|surface|ground|canvas|page|base)\b|\bbg-\[", I)
HIDDEN_UNTIL_SCROLL = re.compile(r"reveal|fade|in-?view|aos|appear|animate", I)
OPACITY_ZERO = re.compile(r"opacity\s*:\s*0(?:\.[0-2]\d*)?\s*(?:;|$|!)", I)
OBSERVER_CLASS = re.compile(r"classList\.(?:add|toggle)\(\s*['\"](?:in|visible|is-visible|in-view|is-in-view|show|shown"
                            r"|revealed|reveal|is-revealed|animate[\w-]*|fade[\w-]*|appear[\w-]*)['\"]", I)

# Rules applied to text a reader sees: text nodes, alt, title, aria-label,
# placeholder, meta description. Text containing {{ is a placeholder and is skipped.
TEXT_RULES = [
    ("eyebrow", re.compile(r"^\s*//\s*\S|\b0\d\s*[\u2014\u2013/|.-]\s*[A-Z]{2,}"),
     "label with a // or numbered prefix"),
    ("leakage", re.compile(r"\b100%\s*(?:client[- ]side|local|private|serverless)", I),
     "describes the build, not the user's task"),
    ("leakage", re.compile(r"\b(?:processed|runs?|running|stored|happens)\s+(?:entirely\s+|fully\s+|100%\s+)?"
                           r"(?:locally|client[- ]side|on[- ]device|in\s+your\s+browser)\b", I),
     "describes the build, not the user's task"),
    ("leakage", re.compile(r"\bbuilt\s+(?:with|using|on)\s+(?:vanilla|react|next(?:\.js)?|vue|svelte|astro|tailwind"
                           r"|hugo|jekyll|gatsby|remix|django|rails|laravel|python|rust|typescript"
                           r"|webassembly|wasm|html|css|gpt|claude|openai)\b", I),
     "names the stack"),
    ("leakage", re.compile(r"\bpowered\s+by\s+(?:react|next(?:\.js)?|vercel|tailwind|openai|gpt[\w.-]*|claude"
                           r"|anthropic|llms?|webassembly|wasm|supabase|firebase)\b", I),
     "names the stack"),
    ("leakage", re.compile(r"\bwritten\s+(?:in|from|with)\s+(?:neovim|vim|emacs|vs\s?code|cursor)\b", I),
     "names the editor"),
    ("leakage", re.compile(r"\bzero\s+dependencies\b|\bno\s+(?:backend|build\s+step|framework)s?\b"
                           r"|\bno\s+(?:mocks?|lorem\s+ipsum)\b", I),
     "describes the build, not the user's task"),
    ("leakage", re.compile(r"\bnot\s+processed\s+yet\b|\bis\s+in\s+the\s+queue\b", I),
     "reports the server's state, not the person's"),
    ("copy", re.compile(r"\b(?:elevate[sd]?|unleash(?:es|ed)?|supercharge[sd]?|streamline[sd]?|empower(?:s|ed|ing)?"
                        r"|unlock(?:s|ed)?|transform(?:s|ed|ative)?|revolutioni[sz]e[sd]?|reimagine[sd]?"
                        r"|seamless(?:ly)?|intuitive|cutting[- ]edge|next[- ]gen(?:eration)?|game[- ]chang(?:er|ing)"
                        r"|effortless(?:ly)?|leverage[sd]?|world[- ]class|state[- ]of[- ]the[- ]art"
                        r"|battle[- ]tested|blazing(?:ly)?[- ]fast|lightning[- ]fast|comprehensive|robust"
                        r"|powerful|unparalleled)\b", I),
     "marketing word"),
    ("copy", re.compile(r"\b(?:it'?s|it\u2019s|this\s+is|we'?re|we\u2019re)\s+not\s+(?:just|only|merely)\b"
                        r"|\bmore\s+than\s+just\b", I),
     "\"not just X, it's Y\" formula"),
    ("copy", re.compile(r"(?:(?:^|(?<=[.!?]\s))[^.!?\n]{1,30}[.!?]\s+){2,}[^.!?\n]{1,30}[.!?]"),
     "three short fragments in a row (slogan)"),
    ("copy", re.compile(r"^\s*(?:ready\s+to|tired\s+of|say\s+goodbye\s+to|imagine\s+a)\b", I),
     "rhetorical sales question"),
    ("evidence", re.compile(r"\b\d{1,3}(?:[,.]\d{3})+\+?\s+(?:teams|users|customers|companies|developers|businesses"
                            r"|people|creators|brands|startups|members|installs|downloads)\b"
                            r"|\b\d+(?:\.\d+)?\s?[kKmM]\+?\s+(?:teams|users|customers|companies|developers"
                            r"|businesses|people|creators|brands|startups|members|installs|downloads)\b", I),
     "customer count: real figure or placeholder"),
    ("evidence", re.compile(r"\b(?:trusted|loved|used|chosen|relied\s+on)\s+by\b", I),
     "social proof claim: real names or placeholder"),
    ("evidence", re.compile(r"\b\d{1,3}(?:\.\d+)?\s?%\s+(?:uptime|faster|less|more|fewer|reduction|increase|savings"
                            r"|accuracy|of\s+(?:teams|users|customers))\b|\b\d+(?:\.\d+)?x\s+(?:faster|more|better"
                            r"|cheaper|less)\b", I),
     "performance figure: real source or placeholder"),
    ("evidence", re.compile(r"\b[1-5](?:\.\d)?\s*(?:/\s*5\b|out\s+of\s+5\b|stars?\b)|\u2605{3,}", I),
     "rating: real source or placeholder"),
    ("evidence", re.compile(r"[$\u20ac\u00a3]\s?\d[\d,]*(?:\.\d{2})?\b", I),
     "price: real figure or placeholder"),
    ("evidence", re.compile(r"\blorem\s+ipsum\b|\bfeature\s+(?:one|two|three|[1-3])\b|\bacme\b|\b(?:john|jane)\s+doe\b", I),
     "filler instead of content or a placeholder"),
]

# Pictographic emoji, older symbols that render as emoji by default, and any
# symbol followed by the emoji variation selector. Ornaments such as \u2726 and \u2713 pass.
EMOJI = re.compile("[\U0001F000-\U0001FAFF]|[\u231a\u231b\u23e9-\u23ec\u23f0\u23f3\u2614\u2615\u2648-\u2653"
                   "\u267f\u2693\u26a1\u26aa\u26ab\u26bd\u26be\u26c4\u26c5\u26ce\u26d4\u26ea\u26f2\u26f3"
                   "\u26f5\u26fa\u26fd\u2705\u270a\u270b\u2728\u274c\u274e\u2753-\u2755\u2757\u2795-\u2797"
                   "\u27b0\u27bf\u2b1b\u2b1c\u2b50\u2b55]|.\ufe0f")

BADGE_WORDS = re.compile(r"\b(?:now\s+live|live|verified|synced|active|online|operational|system(?:s)?\s+ready"
                         r"|all\s+systems\s+(?:operational|go|normal)|status:\s*\w+)\b", I)
BADGE_CAPS = re.compile(r"\b(?:NOW LIVE|LIVE|VERIFIED|SYNCED|ACTIVE|ONLINE|OPERATIONAL|READY)\b")
BADGE_ALONE = re.compile(r"[\W\d_]*(?:now\s+live|live|verified|synced|active|online|operational|ready"
                         r"|system\s+ready)[\W\d_]*", I)
BADGE_CLASS = re.compile(r"badge|pill|chip|tag|status|dot|indicator|label|rounded-full", I)
INSTRUCTION_LABEL = re.compile(r"^\s*(?:select|choose|pick|enter|fill|add|upload|please|first)\b|\s+to\s+\w+", I)

CONTAINER_TAGS = {"div", "section", "article", "aside", "li", "figure", "blockquote", "ul", "ol",
                  "header", "footer", "form", "details", "fieldset", "main", "nav"}
VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta",
             "param", "source", "track", "wbr"}
SKIP_TEXT_TAGS = {"script", "style", "noscript", "code", "pre", "kbd", "samp"}
TEXT_ATTRS = {"alt", "title", "aria-label", "placeholder"}
CONTEXT_TAGS = {"h1": "heading", "h2": "heading", "h3": "heading", "h4": "heading", "h5": "heading",
                "h6": "heading", "button": "button", "a": "link", "li": "list item", "nav": "navigation",
                "label": "label", "summary": "summary", "th": "table header", "title": "page title"}

UPPER = re.compile(r"text-transform\s*:\s*uppercase", I)
MONO_FAMILY = re.compile(r"font-family\s*:[^;]*(?:mono|courier|consolas|menlo)|font-family\s*:\s*var\(--[\w-]*mono", I)
SPACING = re.compile(r"letter-spacing\s*:\s*(0?\.\d+|\d+(?:\.\d+)?)(em|rem|px)", I)
FONT_SIZE = re.compile(r"font-size\s*:\s*(\d+(?:\.\d+)?)(px|rem|em)", I)
BORDER = re.compile(r"\bborder(?:-width)?\s*:\s*[^;]*\b[1-3]px\b[^;]*\b(?:solid|dashed)", I)
RADIUS = re.compile(r"border-radius\s*:\s*(\d+(?:\.\d+)?)(px|rem|em)", I)
TAB_SELECTOR = re.compile(r"tab|tag|tape|badge|pill|ribbon|label|flag|nail|chip|sticker", I)
NEG_TOP = re.compile(r"(?:^|[;\s{])top\s*:\s*-\d", I)
ABSOLUTE = re.compile(r"position\s*:\s*absolute", I)
PILL_RADIUS = re.compile(r"border-radius\s*:\s*(?:9{3,}px|[5-9]\dpx|[1-9]\d{2}px|\d+(?:\.\d+)?rem|50%)", I)
LAST_COMPOUND_CLASSES = re.compile(r"\.([A-Za-z_][\w-]*)")


def is_cream(hex_value):
    h = hex_value.lower()
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    # Near-white with a warm cast. Saturated tints such as a peach row highlight pass.
    return r >= 0xF3 and r >= g >= b and g >= r - 0x0A and b >= r - 0x14 and r - b >= 5


def px(value, unit):
    v = float(value)
    return v * 16 if unit.lower() in ("rem", "em") else v


def line_of(text, index):
    return text.count("\n", 0, index) + 1


class Report:
    """One entry per file, line and smell; several messages on a line are joined."""

    def __init__(self):
        self.hits = {}

    def add(self, path, line, category, message, excerpt):
        key = (path, line, category)
        if key in self.hits:
            messages = self.hits[key][0]
            if any(m.startswith(message) for m in messages):
                return
            messages[:] = [m for m in messages if not message.startswith(m)] + [message]
            return
        excerpt = " ".join(excerpt.split())
        if len(excerpt) > 110:
            excerpt = excerpt[:107] + "..."
        self.hits[key] = ([message], excerpt)


def css_blocks(text):
    """Innermost CSS rule blocks as (selector, body, line), in one linear pass."""
    newlines = [m.start() for m in re.finditer("\n", text)]
    braces = [m.start() for m in re.finditer(r"[{}]", text)]
    prev = -1
    for k, pos in enumerate(braces):
        if text[pos] == "{" and k + 1 < len(braces) and text[braces[k + 1]] == "}":
            body = text[pos + 1:braces[k + 1]]
            if ":" in body:
                selector = text[prev + 1:pos].strip().split("\n")[-1].strip()
                yield selector, body, bisect.bisect_left(newlines, pos + 1) + 1
        prev = pos


def boxed_classes(texts):
    """Class names whose CSS draws a bordered, rounded box."""
    boxed = set()
    for text in texts:
        for selector, body, _ in css_blocks(text):
            if not BORDER.search(body):
                continue
            radius = RADIUS.search(body)
            if not radius or px(*radius.groups()) < 6:
                continue
            for part in selector.split(","):
                compound = part.strip().split()[-1] if part.strip() else ""
                if ":" in compound:
                    continue
                boxed.update(LAST_COMPOUND_CLASSES.findall(compound))
    return boxed


def is_label_style(body):
    spacing = SPACING.search(body)
    if not spacing or not (UPPER.search(body) or MONO_FAMILY.search(body)):
        return False
    value, unit = spacing.groups()
    wide = float(value) >= 0.05 if unit.lower() in ("em", "rem") else float(value) >= 1
    size = FONT_SIZE.search(body)
    return wide and (size is None or px(*size.groups()) <= 14)


def label_classes(texts):
    """Class names whose CSS draws a small uppercase or monospace label."""
    labels = set()
    for text in texts:
        for selector, body, _ in css_blocks(text):
            if is_label_style(body):
                for part in selector.split(","):
                    compound = part.strip().split()[-1] if part.strip() else ""
                    if ":" not in compound:
                        labels.update(LAST_COMPOUND_CLASSES.findall(compound))
    return labels


def scan_css(path, text, report):
    for selector, body, line in css_blocks(text):
        if NEG_TOP.search(body) and ABSOLUTE.search(body) and (
                PILL_RADIUS.search(body) or TAB_SELECTOR.search(selector)):
            report.add(path, line, "cards", "pill tab sticking out of a container edge", selector)
        if HIDDEN_UNTIL_SCROLL.search(selector) and OPACITY_ZERO.search(body):
            report.add(path, line, "motion", "content hidden until it scrolls into view", selector)
    if "IntersectionObserver" in text:
        for m in OBSERVER_CLASS.finditer(text):
            report.add(path, line_of(text, m.start()), "motion", "content that fades in on scroll",
                       text[text.rfind("\n", 0, m.start()) + 1:text.find("\n", m.start())])


def scan_lines(path, text, report):
    for n, line in enumerate(text.split("\n"), 1):
        for category, rx, message in CODE_RULES:
            if rx.search(line):
                report.add(path, n, category, message, line)
        if FONT_LINE.search(line):
            if SERIF_FONTS.search(line):
                report.add(path, n, "second-order", "editorial display serif", line)
            if MONO_FONTS.search(line):
                report.add(path, n, "second-order", "monospace webfont: check it is used only for code", line)
        for m in HEX.finditer(line if BACKGROUND_LINE.search(line) else ""):
            if is_cream(m.group(1)):
                report.add(path, n, "second-order", "warm cream background", line)
                break


def scan_text(path, text, line, report, context=None):
    if "{{" in text or not text.strip():
        return
    for category, rx, message in TEXT_RULES:
        for m in rx.finditer(text):
            report.add(path, line + text.count("\n", 0, m.start()), category, message, text)
            break
    m = EMOJI.search(text)
    if m:
        where = " in " + context if context else ""
        report.add(path, line + text.count("\n", 0, m.start()), "emoji", "emoji" + where, text)


TAILWIND_LABEL = re.compile(r"(?=.*\buppercase\b)(?=.*\btracking-(?:wide|wider|widest|\[))(?=.*\btext-(?:xs|sm|\[))")
HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}


class PageParser(HTMLParser):
    def __init__(self, path, report, boxed, labels):
        super().__init__(convert_charrefs=True)
        self.path, self.report, self.boxed, self.labels = path, report, boxed, labels
        self.stack = []  # frames: tag, classes, boxed, attrs, line, text, last_child

    def _is_boxed(self, tag, classes):
        if tag not in CONTAINER_TAGS:
            return False
        if any(c in self.boxed for c in classes):
            return True
        joined = " ".join(classes)
        return bool(re.search(r"\bborder\b", joined) and re.search(r"\brounded-(?:lg|xl|2xl|3xl)\b", joined))

    def _is_label(self, frame):
        return any(c in self.labels for c in frame["classes"]) or bool(TAILWIND_LABEL.search(" ".join(frame["classes"])))

    def _context(self):
        for frame in reversed(self.stack):
            if frame["tag"] in CONTEXT_TAGS:
                return CONTEXT_TAGS[frame["tag"]]
        return None

    def handle_starttag(self, tag, attrs):
        line = self.getpos()[0]
        a = dict(attrs)
        classes = (a.get("class") or a.get("classname") or "").split()
        for name in TEXT_ATTRS:
            if a.get(name):
                scan_text(self.path, a[name], line, self.report)
        if tag == "meta" and a.get("content") and (
                (a.get("name") or "").lower() == "description" or (a.get("property") or "").startswith("og:")):
            scan_text(self.path, a["content"], line, self.report)
        if tag in HEADINGS and self.stack:
            prev = self.stack[-1]["last_child"]
            if prev and self._is_label(prev):
                self.report.add(self.path, prev["line"], "eyebrow", "small uppercase label above a heading",
                                prev["text"] or "<%s class=\"%s\">" % (prev["tag"], " ".join(prev["classes"])))
        boxed = self._is_boxed(tag, classes)
        if boxed and any(frame["boxed"] for frame in self.stack):
            self.report.add(self.path, line, "cards", "bordered box inside a bordered box",
                            "<%s class=\"%s\">" % (tag, " ".join(classes)))
        if tag not in VOID_TAGS:
            self.stack.append({"tag": tag, "classes": classes, "boxed": boxed, "attrs": a,
                               "line": line, "text": "", "last_child": None})

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID_TAGS and self.stack and self.stack[-1]["tag"] == tag:
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i]["tag"] == tag:
                closed = self.stack[i]
                del self.stack[i:]
                if self.stack:
                    self.stack[-1]["last_child"] = closed
                    self.stack[-1]["text"] = (self.stack[-1]["text"] + " " + closed["text"]).strip()[:120]
                return

    def handle_data(self, data):
        if any(frame["tag"] in SKIP_TEXT_TAGS for frame in self.stack):
            return
        line = self.getpos()[0]
        scan_text(self.path, data, line, self.report, self._context())
        text = data.strip()
        if self.stack and text:
            self.stack[-1]["text"] = (self.stack[-1]["text"] + " " + text).strip()[:120]
        if not text or "{{" in text:
            return
        if len(text) <= 40 and BADGE_WORDS.search(text):
            near = self.stack[-3:]
            shouted = text.isupper() or BADGE_CAPS.search(text)
            alone = BADGE_ALONE.fullmatch(text)
            if shouted or (alone and any(BADGE_CLASS.search(" ".join(f["classes"])) for f in near)):
                self.report.add(self.path, line, "badge", "status badge on a normal state", text)
        top = self.stack[-1] if self.stack else None
        if top and top["tag"] == "button" and "disabled" in top["attrs"]:
            if INSTRUCTION_LABEL.search(text):
                self.report.add(self.path, line, "copy", "disabled button labelled with an instruction", text)


STRING_LITERAL = re.compile(r"([\"'`])((?:\\.|(?!\1).){4,}?)\1")
JSX_TEXT = re.compile(r">([^<>{}]+)<")


def scan_component_text(path, text, report):
    """Copy inside JS strings and JSX text, line by line."""
    for n, line in enumerate(text.split("\n"), 1):
        stripped = line.strip()
        if not stripped or stripped.startswith(("//", "/*", "*", "import ", "export ", "require(")):
            continue
        pieces = [m.group(1) for m in JSX_TEXT.finditer(line)]
        pieces += [m.group(2) for m in STRING_LITERAL.finditer(line)
                   if " " in m.group(2) and not re.search(r"[{};]|^\s*[\w-]+(?:\s+[\w:-]+)*\s*$", m.group(2))]
        for piece in pieces:
            scan_text(path, piece, n, report)


def iter_files(paths):
    for p in paths:
        if os.path.isfile(p):
            yield p
            continue
        for root, dirs, files in os.walk(p):
            dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS and not d.startswith("."))
            for f in sorted(files):
                if os.path.splitext(f)[1].lower() in HTML_EXTS | CODE_EXTS and not f.endswith(".min.js"):
                    yield os.path.join(root, f)


def read(path):
    with open(path, encoding="utf-8", errors="replace") as fh:
        return fh.read()


def scan(paths):
    report = Report()
    files = list(dict.fromkeys(iter_files(paths)))
    css_by_dir = {}
    for f in files:
        css_by_dir.setdefault(os.path.dirname(f), []).append(read(f))
    boxed_by_dir = {d: boxed_classes(texts) for d, texts in css_by_dir.items()}
    labels_by_dir = {d: label_classes(texts) for d, texts in css_by_dir.items()}
    for f in files:
        text = read(f)
        ext = os.path.splitext(f)[1].lower()
        scan_lines(f, text, report)
        scan_css(f, text, report)
        if ext in HTML_EXTS:
            folder = os.path.dirname(f)
            parser = PageParser(f, report, boxed_by_dir.get(folder, set()), labels_by_dir.get(folder, set()))
            parser.feed(text)
            parser.close()
        elif ext in {".js", ".mjs", ".ts", ".jsx", ".tsx"}:
            scan_component_text(f, text, report)
        if ext in {".jsx", ".tsx"}:
            folder = os.path.dirname(f)
            parser = PageParser(f, report, boxed_by_dir.get(folder, set()), labels_by_dir.get(folder, set()))
            parser.feed(text)
            parser.close()
    return files, report


def main(argv=None):
    ap = argparse.ArgumentParser(description="List UI slop candidates with file, line and smell.")
    ap.add_argument("paths", nargs="+", help="files or folders to scan")
    ap.add_argument("--strict", action="store_true", help="exit with status 1 when any candidate is found")
    args = ap.parse_args(argv)

    missing = [p for p in args.paths if not os.path.exists(p)]
    if missing:
        ap.error("not found: " + ", ".join(missing))

    files, report = scan(args.paths)
    hits = sorted(report.hits.items(), key=lambda kv: (kv[0][0], kv[0][1], CATEGORIES.index(kv[0][2])))
    for (path, line, category), (messages, excerpt) in hits:
        print("%s:%d  %s: %s" % (path, line, category, "; ".join(messages)))
        print("    " + excerpt)
    counts = {}
    for (_, _, category) in report.hits:
        counts[category] = counts.get(category, 0) + 1
    summary = ", ".join("%s %d" % (c, counts[c]) for c in CATEGORIES if c in counts)
    print()
    if hits:
        print("%d candidates in %d files scanned (%s)." % (len(hits), len(files), summary))
        print("Each one is a candidate: keep it only if the brief asks for it, and say why.")
    else:
        print("No candidates in %d files scanned." % len(files))
    return 1 if (args.strict and hits) else 0


if __name__ == "__main__":
    sys.exit(main())

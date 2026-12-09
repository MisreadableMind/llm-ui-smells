# anti-slop-ui

Language models decorate interfaces in the same ways: a small uppercase label above every heading, a pulsing "Live" badge on a page that never changes, indigo gradients, cards inside cards, emoji on every button, slogans, and copy about the tech stack. This skill teaches a coding agent to leave those out when it builds a page and to find them when it reviews one. It includes a scanner that lists candidates with file and line.

The rule behind every check is one question: does this element show a state, set the hierarchy or point the reader to the next action? An element that does none of these is decoration, and the skill removes it.

## What it checks

| Smell | Example |
|---|---|
| Unmotivated motion | Parallax, fade-up on scroll, glowing orbs, glass blur |
| Eyebrows | `// 01 — OVERVIEW` above a heading that already names the section |
| Context leakage | `100% client-side`, `Built with Next.js` |
| Badges for normal states | `LIVE`, `VERIFIED` and `SYNCED` with a pulsing dot |
| Purple and aurora | `#6366f1` buttons, diagonal gradients, gradient headline text |
| Card overuse | Cards inside cards, pill tabs on card edges |
| Emoji decoration | `🚀 Get started` |
| Performative copy | `Elevate`, `Unleash`, "It's not just X, it's Y" |
| The second-order trap | Cream paper, Fraunces with JetBrains Mono, terracotta |
| Invented evidence | `Trusted by 10,000+ teams`, star ratings, testimonials |

A brief or brand guide overrides every check. If the brief asks for a glassmorphic or terminal look, the skill builds it and applies the remaining checks inside it.

## Install

For Claude Code, clone the repository and copy the skill folder into your personal skills folder:

```bash
git clone https://github.com/MisreadableMind/llm-ui-smells.git
cd llm-ui-smells
mkdir -p ~/.claude/skills && cp -R skills/anti-slop-ui ~/.claude/skills/
```

To use it in one project only, copy it into that project's `.claude/skills/` folder instead. In the Claude apps, zip `skills/anti-slop-ui` and upload the zip as a custom skill.

## Run the scanner on its own

The scanner needs Python 3.9 or later and nothing else. It reads HTML, CSS, JS, JSX, TSX, Vue, Svelte and Astro files.

```bash
python3 skills/anti-slop-ui/scripts/slop_scan.py tests/fixtures/before.html
```

An excerpt of its output:

```text
tests/fixtures/before.html:43  motion: glass blur
    backdrop-filter: blur(16px) saturate(180%);
tests/fixtures/before.html:264  badge: status badge on a normal state
    LIVE
tests/fixtures/before.html:277  eyebrow: eyebrow class; label with a // or numbered prefix; small uppercase label above a heading
    <span class="eyebrow" data-smell="1">// 00 — THE FIELD GUIDE</span>
tests/fixtures/before.html:346  copy: disabled button labelled with an instruction
    Select a screen to audit
```

Each hit is a candidate. Keep the ones the brief asks for and fix the rest. Add `--strict` to exit with status 1 when any candidate is found, which lets a CI job fail on new slop.

## Tests

`tests/fixtures/before.html` is a landing page built to contain every smell, with each one marked by a `data-smell` attribute. `tests/fixtures/after.html` is the same page with the smells removed. The tests check that the scanner finds every marked smell in the first page and nothing in the second. Three small Vue, Svelte and Astro components in `tests/fixtures/frameworks/` check the component formats.

```bash
python3 -m unittest discover tests
```

## Layout

```text
skills/anti-slop-ui/
  SKILL.md                    instructions the agent reads
  references/smells.md        specimens, causes and fixes for each smell
  references/landing-pages.md patterns specific to landing pages
  scripts/slop_scan.py        the scanner
tests/
  fixtures/before.html
  fixtures/after.html
  fixtures/frameworks/        Vue, Svelte and Astro samples
  test_slop_scan.py
```

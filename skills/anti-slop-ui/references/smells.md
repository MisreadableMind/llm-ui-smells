# The smells in detail

Each section gives what the smell looks like, why models produce it, the fix, a before-and-after pair and what the scanner can and cannot see. Specimens in code spans are quoted as models write them.

## Contents

- Unmotivated motion
- Eyebrows
- Context leakage
- Badges for normal states
- Purple and aurora
- Card overuse
- Emoji decoration
- Performative copy
- The second-order trap
- Invented evidence

## Unmotivated motion

Models add movement that follows nothing: orbs that drift with the scroll, sections that fade up as they enter the screen, a navigation bar behind frosted glass, a card with a rotating gradient border. The patterns are common on template sites, and they make a page look worked-on at a glance.

Motion stays when it explains content (a chart drawing its data, a diagram assembling in order) or shows progress (an upload bar, a spinner while a request runs). Everything else goes, and the page should read the same with `prefers-reduced-motion` on.

```css
/* before */
.orb { filter: blur(80px); }
.reveal { opacity: 0; transform: translateY(28px); transition: opacity .8s, transform .8s; }
.nav { backdrop-filter: blur(16px); }

/* after */
.nav { background: #fff; border-bottom: 1px solid #ddd; }
```

The scanner flags glass blur, large blurs, parallax, scroll listeners, content hidden until it scrolls into view, rotating gradient borders and glow shadows. It cannot tell whether a scroll listener moves decoration or updates a progress indicator, so read each hit.

## Eyebrows

A small uppercase, letter-spaced or monospace label sits above a heading: `// 02 — CONFIGURATION MODULE` above "Project settings", or `01 — THE PROBLEM` above every section. The model borrows the look of engineering tools to make a plain container seem technical, without the purpose those labels have in the tools.

Delete the label when the heading already names the section, which it almost always does. Monospace belongs to code, terminal output and serial numbers. A label that carries real information, such as a room name above a session title in a conference schedule, can stay, set in the body face.

```html
<!-- before -->
<span class="eyebrow">// 02 — CONFIGURATION MODULE</span>
<h2>Project settings</h2>

<!-- after -->
<h2>Project settings</h2>
```

The scanner flags labels styled small and uppercase or monospace that sit directly before a heading, classes named `eyebrow`, `kicker` or `overline`, and text that starts with `//` or a numbered prefix.

## Context leakage

The interface explains its own construction: `Built with Hugo. Written from Neovim.`, `All files processed locally in your browser for privacy.` on an internal tool, `One campus. One app.` lifted from the client brief, `Your upload is in the queue.` where the person wants to know when their file is ready, or a button reading `Save 3 contacts as known people` because the database field is `relation: known`. The model does not separate what it was told from what the user reads.

Read every string as the person using the page. If they do not care about the build tool, the architecture or the brief, delete the string. Server state becomes the person's state: "Ready in about 2 minutes" instead of "In the queue".

```html
<!-- before -->
<p class="tech">⚡ Built with vanilla HTML · Zero dependencies · 100% client-side</p>

<!-- after: nothing, or a sentence about the reader's task -->
```

The scanner flags phrases that name stacks, editors and processing location, and two common server-state phrases. Leakage written in ordinary words ("one campus, one app") needs a human read against the brief.

## Badges for normal states

Status indicators report nothing: an `ACTIVE` badge on a student profile that is always active while the student is signed in, a `VERIFIED` pill beside an internal logo, `LIVE`, `SYNCED` or `SYSTEM READY` on a static page, each with a pulsing green dot. Training data holds many landing pages with simulated dashboards, and the model reproduces their furniture.

A badge marks a state that is exceptional or changing: `Disconnected`, `Error`, `Syncing (3 items left)`. A normal, permanent state gets no badge. A badge animates only while the process it reports is running.

```html
<!-- before -->
<span class="badge"><span class="dot pulse"></span>LIVE</span>

<!-- after: no badge; when sync fails -->
<span class="badge badge--error">Sync failed, retrying in 30 s</span>
```

The scanner flags pulse, ping and blink animations and short status words in badge-like elements or in capitals.

## Purple and aurora

The model picks an indigo or violet primary (`#6366f1`, `#8b5cf6`) without being asked, runs 135-degree gradients across buttons and headlines, and puts large blurred color blobs behind the hero. The scheme recurs across the template libraries models learn from.

Use neutrals with one flat accent taken from the brand. A gradient has to do a job, such as showing a range on a heat scale; otherwise use a solid color.

```css
/* before */
.btn { background: linear-gradient(135deg, #6366f1, #8b5cf6); box-shadow: 0 10px 30px rgba(99,102,241,.75); }

/* after */
.btn { background: #0b5cad; color: #fff; }
```

The scanner flags Tailwind's indigo, violet, purple and fuchsia values (hex, rgb and class names), diagonal gradients and gradient text.

## Card overuse

Every block sits in a bordered, rounded, shadowed container, often with a pill tab sticking out of its top edge, nested inside another card, inside a `repeat(auto-fit, minmax(280px, 1fr))` grid of identical cards. Models handle whitespace and hierarchy poorly, so they wrap content instead of spacing it: `border border-slate-200 rounded-xl p-4 shadow-sm`.

Separate content with spacing, divider rules and differences in type size and weight. Give the page a priority: the primary area large, secondary detail compact, and no card inside a card.

```html
<!-- before -->
<div class="card"><span class="tab">SMELL 01</span>
  <h3>Eyebrows</h3>
  <div class="card"><div class="card">Pro tip ...</div></div>
</div>

<!-- after -->
<li class="row"><h3>Eyebrows</h3><p>Labels above headings that already name the section.</p></li>
```

The scanner flags bordered, rounded boxes nested in other bordered boxes (from the page's CSS or Tailwind classes), pill tabs positioned above a container's edge, and auto-fit grids of equal cards. Whether a grid of cards is the right structure needs a human read.

## Emoji decoration

Headings, navigation links, buttons and bullets each start with an emoji: `🚀 Fast performance`, `✨ Smart workflows`, `💡 Pro tip`. Emoji give a model icons without an icon library.

Remove emoji from headings, navigation, buttons and bullets. Where an item needs an icon, use one single-weight set such as Lucide, Phosphor or Heroicons, and add the icon only where it makes the item clearer.

```html
<!-- before -->
<a href="#pricing">💰 Pricing</a>

<!-- after -->
<a href="#pricing">Pricing</a>
```

The scanner flags pictographic emoji in visible text and names the context (heading, button, link, list item). Typographic ornaments such as `✦` and `✓` pass.

## Performative copy

Screens read like the landing page of an insecure startup:

| Pattern | Specimen |
|---|---|
| Verbs | `Elevate`, `Supercharge`, `Unleash`, `Streamline`, `Empower`, `Unlock`, `Transform` |
| Taglines | `Experience the power of task management with our cutting-edge intuitive interface.` |
| Empty formulas | `It's not just a dashboard — it's your command center.` |
| Slogan stacks | `Thoughtful practice. Your pace. Your progress.` |
| A hint that repeats its button | `[Add a reference]` with "Add a reference to something whose value you know." |
| A disabled button labelled with an instruction | `[Select items to import]` |

Raters reward enthusiastic prose, and a model that does not know what a screen does fills the gap with optimism. Write literal copy in the words a person would use, and label buttons with their action.

| Before | After |
|---|---|
| `Supercharge your team's velocity with next-generation issue tracking.` | Assign bugs, track progress and ship updates. |
| `Welcome back, Alex! ✨ Ready to unleash today's potential?` | Open tasks |
| `[Select items to import]`, disabled | `[Import]`, disabled until items are selected |

The scanner flags the common marketing words, the "not just" formula, runs of three short fragments, rhetorical sales questions ("Ready to...?") and disabled buttons whose label is an instruction. It cannot see a hint that repeats its button; read the copy beside each control.

## The second-order trap

Asked to avoid the purple template, a model over-corrects into the indie-hacker look: cream paper (`#FBF9F5`), a high-contrast serif such as Fraunces, Playfair or Cormorant paired with JetBrains Mono, terracotta, clay and sage accents, and `//` before headings. The counter-trend has become an average of its own.

Match the design to the medium and the domain. An inventory tracker for a warehouse should not look like an apothecary catalogue, and a children's bookshop should not look like a terminal. When the brand gives no direction, ask what the people in that domain already use and trust.

The scanner flags warm cream backgrounds, the display serifs above, monospace webfonts and palette tokens named cream, clay, sage or terracotta. Whether the direction fits the domain is a judgment call.

## Invented evidence

Landing pages need proof, and a model with no facts invents it: `Trusted by 10,000+ teams`, a strip of customer logos, testimonials with names and job titles, `4.9/5` ratings, `99.99% uptime`, `3x faster`, three pricing tiers with prices. Presented as real, these are false claims about a real business.

Use only facts the user supplied. Everything else becomes a visible placeholder, such as `{{CUSTOMER_COUNT}}`, `{{TESTIMONIAL_1_QUOTE}}` or `{{PRICE_MONTHLY}}`, listed in the handover. Product and feature copy you write is not evidence and needs no placeholder; claims about customers, results and money do. A section with nothing real to show, such as a logo strip with no logos, is better removed than filled.

```html
<!-- before -->
<p>Trusted by 10,000+ teams worldwide</p>

<!-- after -->
<p>Used by {{CUSTOMER_COUNT}} teams, including {{CUSTOMER_NAMES}}</p>
```

The scanner flags customer counts, "trusted by" claims, percentages and multipliers, ratings, prices, testimonial and logo-wall blocks, and filler such as "Lorem ipsum" or "Acme". Text containing `{{` is skipped.

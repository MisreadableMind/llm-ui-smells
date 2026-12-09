---
name: anti-slop-ui
description: Build and review web interfaces without the decoration language models add by default, such as small uppercase labels above headings, pulsing "Live" badges, indigo-violet gradients and blurred color blobs, glass blur, cards inside cards, emoji in headings and buttons, startup slogans, copy about the tech stack, and invented customer counts, ratings or testimonials. Use it whenever you generate, restyle or review a landing page, marketing site, dashboard, app screen or UI component, whenever a user says a page looks AI-generated, templated, generic or like slop, and before you hand over any UI. Includes a scanner that lists candidate smells with file and line.
---

# Anti-slop UI

Every element on a screen should show a state, set the hierarchy or point the reader to the next action. Language models add elements that do none of these. This skill names those patterns (smells), gives the fix for each and ships a scanner for the ones a pattern match can find.

## Why models produce these patterns

Three causes account for most of them. A model picks the most probable output, so without constraints its choices drift toward the average of public templates: indigo buttons, rounded cards, three-column feature grids. Models are tuned partly on human ratings, and a rater who reads fast rewards output that looks finished and effortful at a glance. A model also mixes its instructions with the user's copy, so "make it run in the browser" becomes a "100% client-side" headline. Each cause points to a place to look: the defaults, the decoration and any copy that repeats the brief.

## What overrides this skill

A brief, brand guide or mockup from the user beats every rule below. The smells describe choices a model makes without being asked. If the brief asks for a glassmorphic hero, a terminal look or a neon palette, build it, and apply the rest of the skill inside it: literal copy, no leaked context, no invented evidence and motion with a reason.

Do not swap one default for another. Black on white with one accent suits an analytics tool and fails a bakery. Take the direction from the product, the audience and the brand. The second-order trap in the table below is what happens when an anti-slop look becomes the new template.

## The test for every element

Before adding a gradient, border, shadow, animation, badge or label, ask whether it shows a state, sets the hierarchy or points to the next action. If it does none of these, leave it out. "It looked too plain without it" does not count as a reason. Motion that explains content passes the test, such as a chart that draws its data or a bar that fills while an upload runs.

## The smells

| Smell | What it looks like | Fix |
|---|---|---|
| Unmotivated motion | Parallax, sections that fade up on scroll, glowing orbs, glass blur, rotating gradient borders | Delete it. Keep motion that explains content or shows progress. |
| Eyebrows | A small uppercase, letter-spaced or monospace label above a heading, such as `// 01 — OVERVIEW` or `SYSTEM STATUS: OPTIMAL` | Delete the label, because the heading already names the section. Use monospace only for code, terminal output and serial numbers. |
| Context leakage | Copy about the stack, architecture, privacy setup, server state, database fields or the brief, such as `100% client-side`, `Built with Next.js` or `Your upload is in the queue` | Read each string as the user would. Delete anything about how the page was built or what the model was told. |
| Badges for normal states | `Live`, `Active`, `Verified`, `Synced` or `System ready`, often beside a pulsing green dot | Badge only a state that is exceptional or changing, such as `Disconnected`, `Error` or `Syncing (3 items left)`. Animate a badge only while a background process runs. |
| Purple and aurora | `#6366f1` or `#8b5cf6` buttons, 135-degree gradients, gradient headline text, blurred color blobs | Use neutrals and one flat accent from the brand. Use a solid color wherever a gradient has no job. |
| Card overuse | Every block in a bordered rounded card, cards inside cards, a pill tab on a card's top edge, a grid of identical cards | Separate content with spacing, divider rules and type size. Make the primary area large and keep secondary detail compact. |
| Emoji decoration | `🚀 Fast performance`, `✨ Get started`, emoji in navigation links and bullets | Remove emoji from headings, navigation, buttons and bullets. Where an item needs an icon, use one single-weight set such as Lucide, Phosphor or Heroicons, and only where the icon makes the item clearer. |
| Performative copy | `Elevate`, `Unleash`, `Supercharge`, `Seamless`; "It's not just X, it's Y"; three-fragment slogans; a hint that repeats its button; a disabled button labelled with an instruction | Say what the thing does in the words a user would use. Label each button with its action and keep it disabled until the action is possible. |
| The second-order trap | Cream paper (`#FBF9F5`), Fraunces or Playfair with JetBrains Mono, terracotta, clay and sage accents, `//` before headings | Take the design from the domain and the brand. |
| Invented evidence | `Trusted by 10,000+ teams`, logo walls, named testimonials, star ratings, uptime figures, prices | Use only facts the user supplied. Mark the rest with visible placeholders such as `{{CUSTOMER_COUNT}}` and list them in the handover. |

`references/smells.md` holds specimens, causes and before-and-after code for each smell. `references/landing-pages.md` covers patterns specific to landing pages, such as the template section order and the announcement pill above the hero; read it before building or reviewing a landing page.

## Building a page

1. Collect the inputs before writing markup: who reads the page, the one action you want from them, the brand colors and type, and the facts you have, such as customer names, figures, prices and quotes. A fact you do not have becomes a visible placeholder, never a guess.
2. Write the copy first. Say what the product does, for whom, and what happens after the click. Headings name their sections and buttons name their actions.
3. Take the visual direction from the brand or, without one, from the domain. With no other guidance, use neutrals, one accent and one type family, and let spacing and rules carry the structure.
4. Build the page, applying the test above to every visual decision.
5. Run the scanner and the checklist, fix what fails, and list every placeholder in the handover so the user knows what to fill in.

## Reviewing a page

1. Run the scanner from this skill's folder on the files or the project folder:
   ```bash
   python3 scripts/slop_scan.py path/to/site
   ```
   It reads HTML, CSS, JS, JSX, TSX, Vue, Svelte and Astro files and prints each candidate with its file, line and smell. `--strict` makes it exit with status 1 when it finds any, for use in CI.
2. Treat each hit as a candidate. Keep a hit the brief asks for and say why; fix the rest. A clean scan is not the goal: never remove something that shows state, such as a tint on low-stock rows or a red border on an invalid field, to silence a hit.
3. Read the page as well, rendered at desktop and phone widths if you can. The scanner cannot judge hierarchy, a hint that repeats its button, copy that restates the brief in plain words, or a section with no job.
4. Report findings in a table with four columns: smell, location, what is there and the fix. Start with what a visitor sees first, which is the hero, the navigation and the primary button. When asked to fix, apply the changes and run the scanner again.

## Checklist before handover

| Check | Passes when |
|---|---|
| Motion | Every animation, gradient, blur and shadow shows state, sets hierarchy or explains content. |
| Labels | No small uppercase or monospace label sits above a heading, and monospace appears only in code, terminal output and serial numbers. |
| Leakage | No string mentions the stack, the architecture, the privacy setup, server state, field names or the brief. |
| Badges | Badges appear only for exceptional or changing states, and only running processes animate. |
| Palette | The page uses neutrals plus one accent from the brand, with no default indigo or violet and no gradient where a solid color works. |
| Containers | Spacing, rules and type size carry the structure, and no card sits inside a card. |
| Icons | Headings, navigation, buttons and bullets carry no emoji, and every icon comes from one set and clarifies its item. |
| Copy | Each heading and button says what the thing is or does, with no slogans and no hint that repeats a button. |
| Direction | The look follows the domain and the brand, not the purple default or the cream-and-serif counter-default. |
| Evidence | Every number, logo, quote and price is real or a visible placeholder. |

If a design choice exists only to show that its creator knew how to make it, delete it.

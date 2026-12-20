---
name: figure
description: Draw diagrams that make one point a reader would otherwise have to piece together from prose - a mechanism, a flow, a race, a lifecycle, or the difference between two options - true to the code or data they describe, in the form the destination can show: an interactive explainer page, editorial or hand-drawn, whose motion and level of detail follow the kind of figure and where it is seen, when it will be opened in a browser or on a phone; the same figure exported as SVG for READMEs; Mermaid, SVG or ASCII where only those render. Every figure is rendered, measured and looked at before it is shipped. Use for architecture diagrams, flowcharts, sequence diagrams, state machines, ER diagrams, before/after and option comparisons, animated or interactive explainers, and for requests like "draw", "diagram this", "visualize the flow", "show the architecture", "add a diagram to the README", "다이어그램 그려줘", "구조도", "흐름도", "그림으로 보여줘", "시퀀스 다이어그램".
---

# Figure

A diagram earns its place when it shows what a reader would otherwise assemble from prose.

Five steps. Do them in order; the last two are not optional.

## 1. Say what the figure claims

Before drawing, write the one sentence the figure proves, such as "The seat limit is checked outside the lock, so concurrent holds all pass". If the sentence or a table is enough, do not draw.

Swap test: would the figure look the same if the claim were false, say if the check sat inside the lock? Then it names parts without showing the mechanism; redraw it.

Pick the kind of diagram from the reader's question, not from what a tool draws easily:

| The claim is about | Draw |
|---|---|
| Who calls whom, where data flows | Flowchart, one reading direction |
| Order over time: requests, retries, races | Sequence diagram |
| How long something takes against a timeout or a window | A timeline on a time scale, one lane per actor, the limit drawn as a line |
| What happens to one thing in each case ("what if my endpoint fails?") | A decision flowchart: each check a diamond, each outcome named, with its timing |
| A lifecycle: which moves are allowed from each state | State diagram |
| Copies that disagree (caches, replicas, servers) | One small card per copy with the value it holds, at each moment that matters |
| How records relate | ER or class diagram |
| Two options, or before and after | The same layout twice, the difference marked |
| A refactor of one function | A step map: old steps in order, joined to where each went, coloured effect or calculation |
| The same relation repeated across many pairs (who may call what, which service owns which table) | A matrix or table, not a web of arrows |
| What a proposal changes (an RFC, a migration) | A responsibility grid as a figure: a row per job, who does it today and after, moved rows marked |
| Several cases of one mechanism (success, timeout, retry) | Small multiples: the same small figure once per case |

**The figure is one part of the page.** Ask what this reader came for and give them that too, around the figure:

| Reader | Besides the figure |
|---|---|
| Reviewers of a bug or a design | The whole functions involved, the lines that matter marked; for a race, a table of the interleaving; for a change, before and after side by side; how you confirmed it |
| Support staff, other non-engineers | A table of what they can do in each state, and the questions they get, answered in their words; no file names |
| Newcomers, often on a phone | A figure at most two columns wide, short numbered steps that read without it, and the traps they will hit |
| An audience at a talk | A slide: the claim in plain words, one row of steps, few words, labels 20 px or more at 1920 wide (`render.py --talk`); caveats below the screen |
| People asking why a setting did not apply | One setting traced through every source, highest first, the value used marked, the rest struck out; what is never read in its own box |
| An incident review | The cause, the change that caused it and the numbers that prove it, at the top; then the fix direction |
| People deciding on a proposal | The decision asked; what it changes but does not say, found in today's code (file:line); its open questions as the agenda |

## 2. Get the facts from the source

Every box and arrow comes from something you read: a file and line, a config, a doc, a log, or the user. Keep a short list as you read (part -> where it came from).

- **Do not draw what systems usually have.** A cache, queue or retry is drawn only if the source shows it.
- **Test every "only" and "always"** against every caller, flag and bypass path, with optional features turned off.
- **Draw one box per real thing:** one database is one box, even when many tables or modules use it.
- **Arrows come from call sites, not from names,** pointing from the part that starts the interaction.
- **Name things for the reader:** the code's names for code, the audience's concepts ("payment worker") for a system. Labels follow the request's language.
- **Copy code, do not paraphrase it.** Text that looks like code is copied from the source; if you shorten it, use plain words.
- **List every effect:** anything that reads or changes the outside world, the clock, randomness and the environment included.
- **Check every "so" and "because".** "Written in one transaction, so the event is never lost" claims a mechanism: confirm in the code what the transaction rolls back, what the lock guards, what happens when a call raises. List the failure paths a reader will meet.
- **Every answer is a claim.** When the page says what something means ("this error means the hold expired"), find every code path that produces it and name them all. Keep a proposal's wording: an open question stays open, and "may need" is not "nobody owns".
- **Mark what you could not check.** If a part matters and you could not confirm it, draw it dashed and label it "assumed", or leave it out and say so.
- **Leave the sources in the figure's source:** `%% api.py:12` in Mermaid, `<!-- api.py:12 -->` in SVG, `src` in a spec.

## 3. Draw only what the claim needs

- **Show the mechanism:** the boundary crossed, the hop added, the check on one side of a lock. Fold what the claim does not turn on into one box ("other services").
- **Aim for 5 to 12 parts;** beyond 15, split.
- **Label every arrow** with what moves or happens: "writes order", "polls every 30 s". If all arrows mean the same thing, say it once in the caption.
- **Comparisons share one layout,** the difference marked, everything else neutral.
- **Encode the claim, not only the parts.** Colour or group by the property the claim turns on: effect against calculation, under the lock against outside it, request time against later. Use it in the code beside the figure too. Draw a decision as a diamond with named exits.
- **One accent colour** for the part the claim is about; colour is never the only signal.
- **Labels of one to four words.**
- **Draw a loop as a cycle:** parts round a ring (`[0,0]`, `[1,0]`, `[1,1]`, `[0,1]`), arrows one way round, exits leaving outward.
- **One reading direction:** left to right for requests, top to bottom for layers. Reorder parts before accepting crossed arrows.
- **One shape per kind of thing** (services, stores, queues, external systems, people); synchronous calls solid, asynchronous ones dashed.
- **Updating a committed figure:** keep its ids, order and positions, so the diff shows only what changed.

## 4. Choose the form the destination can show

- **Anywhere a browser opens it** (a page, a phone, a review, a talk): a page. Plan it before choosing a tool: the claim as the title, the figure, and what this reader needs besides it (step 1). Then draw it one of two ways.
  - **The explainer kit** (`assets/explainer.html`) when the figure is boxes, stores, calls, a sequence, states or a before/after of those. You write a JSON spec; the kit builds the page. See `references/explainer.md`.
  - **A page written by hand** whenever step 1's table picked what the kit does not draw: a decision flowchart, cards per copy, a step map, a chart, a timeline. Do not swap in a kit sequence or state diagram because it is easier. One self-contained HTML file with an inline SVG, keeping the kit's rules: the claim as the title, light and dark, nothing under 11 px or hidden on a 390 px phone, no libraries. `references/svg.md` has the look.
- **A README, or a doc that shows only Markdown and images:** write the explainer spec, then export its figure as a standalone SVG with `render.py page.html --svg figure.svg`. On GitHub, show the `.light.svg` and `.dark.svg` it writes in a `<picture>` element (see `references/explainer.md`). Link to a page only where it is served: GitHub shows an `.html` file as source. Rewrite notes to maintainers around the figure for the reader.
- **Mermaid** when the project uses it or it goes in a PR or issue comment; see `references/mermaid.md`.
- **Hand-written SVG** for what the kit cannot lay out (a chart, a timeline); see `references/svg.md`.
- **A terminal or code comment:** ASCII, at most 80 columns.
- **In a repository,** follow the project's existing diagrams; commit a figure's source only where the project keeps diagram sources, not in folders readers browse.

Motion serves the claim: each step is one event, and only what it is about moves.

## 5. Render it, look at it, check it against the source

1. **Measure it.** Run `python3 <this skill's folder>/scripts/render.py FILE --fit WIDTH`, where WIDTH is the shown width: 770 for a GitHub README. FILE can be `.html`, `.svg`, `.mmd` or Markdown with `mermaid` blocks. It renders light and dark as the destination shows it (a page also on a 390 px phone, at every step) and prints what it measured: overlapping text, text under 11 px, contrast under 3:1, Mermaid errors, sideways scrolling. It needs Chrome, Chromium or Edge.
2. **Fix every error, and render again.** Text too small means the figure is too wide: split it, turn it or shorten labels; do not shrink the font.
3. **Look at the PNGs,** light, dark, phone and every step. Is the claim visible within a few seconds? Does every arrow end where it should? Does each step light only what its text describes?
4. **Read it as a stranger.** From the PNG alone, write down who starts each arrow, what crosses it, and what decides each branch. Compare it with your source list. A caption cannot fix a wrong or unlabelled arrow; fix the arrow.
5. **Check it against the source once more:** every part, every arrow and every quoted line of code, including where each step sits (inside or outside a loop, a lock, a transaction). Delete anything without a source.

If nothing can render it, say so in the reply. A Mermaid block you have not run is a guess.

## Deliver

- **A caption** under the figure, which states the claim from step 1 and what was left out ("auth and retries omitted").
- **For SVG,** `role="img"` and an `aria-label` carrying the claim.
- **The reply** says where the figure is, its claim, what was left out or assumed, and the source of anything a reader might doubt, in under about 150 words.

# Figure

Diagrams that make one point, true to the code or data they describe, and rendered and looked at before they ship. When the reader has a browser, the figure is an explainer page: the agent writes a short spec of parts, links and steps, and a small kit lays it out, draws it in an editorial or hand-drawn look, and decides how much it moves and how much it says from the kind of figure and where it will be seen.

One skill in the open [Agent Skills](https://agentskills.io) format (`SKILL.md`), so it works in Claude Code, Codex and other agents that read skills. It is about 2,000 words; the explainer, SVG and Mermaid notes load only when that form is used.

## What it changes

- **A claim before a drawing.** The agent writes the one sentence the figure proves, then draws only what that sentence turns on: the boundary crossed, the hop added, the check on the wrong side of a lock. If a sentence or a table says it better, it does not draw.
- **The right kind of diagram.** Flows get a flowchart, races and retries a sequence diagram, lifecycles a state diagram, and two options the same layout twice with the difference marked.
- **True to the source.** Every box and arrow comes from something read, such as a file and line. Arrows come from call sites, not from names, and an installed but unused dependency is not a box.
- **Labelled arrows, one accent, short labels.** An arrow says what moves ("writes order", "every 5 s"). One colour marks the part the claim is about, and colour is never the only signal.
- **A page planned for its reader.** Reviewers get the whole functions with line numbers and the lines that matter marked, an interleaving table for a race, and before and after side by side; support staff get a table of what they can do and the questions they get, in their words; newcomers on a phone get short steps and the traps; a talk gets one figure as wide as the screen. Every answer the page gives is checked against every code path that leads to it.
- **Explainer pages for anything opened in a browser.** `assets/explainer.html` is one self-contained file (no libraries, no network). The agent writes a JSON spec; the kit sizes a grid to the labels, routes the arrows, draws parts by shape (stores as cylinders, systems you do not own with a double border), and builds the page: the claim as the headline, step controls, each step's text and code, tap a part to trace its links, light and dark. Parts can be coloured by the role the claim turns on (effects against calculations), with a legend. On a phone the figure is drawn larger and fitted to the width, and nothing is hidden. When the point needs what the kit does not draw, such as decisions as diamonds, the agent writes the page by hand and the same checks apply.
- **Motion and detail chosen for you, and easy to override.** A flow stands still until you tap it, a race plays its steps once, a lifecycle answers taps, a before/after slides between the two, and a pipeline keeps its main path moving. A README or talk gets the brief version, a page the standard one, a design review the code and sources. The request, the page, the address (`?motion=still`, `?density=deep`, `?look=sketch`) and the reader's own Display switch can each change it, and a reader who asks for less motion gets none.
- **The same figure where only images render.** `render.py page.html --svg figure.svg` exports it as a standalone SVG for a README that moves only along the key path, plus fixed light and dark copies for a `<picture>` element, which follows GitHub's theme; a before/after exports as one figure; Mermaid when the project already uses it; ASCII for terminals.
- **Measured at the width it will be shown.** `scripts/render.py` renders a page on a laptop and a 390 px phone (an explainer at every step) and reports a page or figure that needs a sideways swipe there, or Mermaid, SVG or Markdown at the destination's width (770 px, the text column of a GitHub README) in light and dark mode, and, with `--talk`, a slide at 1920 px with text under 20 px; it measures what eyes miss: Mermaid syntax errors and labels it could not render, text overlapping text or leaving the figure, text under 11 px at that width, contrast under 3:1, and text spilling over its box or running into one. In an ordinary page or a slide deck it also reports HTML text that overlaps, is cut off or leaves its slide, and photographs every slide.
- **Read as a stranger, then rechecked.** From the image alone the agent writes who starts each arrow and what crosses it, compares that with the code, and walks every part against its source. Sources stay in the figure's source as comments; anything unchecked is drawn dashed and marked assumed.

Traps it catches: an SVG that looks right inside a page but turns invisible as a README image in dark mode, because `currentColor` falls back to black there; a six-participant sequence diagram whose text GitHub shrinks to 7 px; a label like `1. Request` that Mermaid renders as "Unsupported markdown".

## Install

```bash
curl -fsSL https://raw.githubusercontent.com/kpiljoong/figure/main/scripts/install.sh | bash
```

This clones the repository to `~/.local/share/figure` and links the skill into `~/.claude/skills` (Claude Code) and `~/.agents/skills` (Codex). Run the same command again to update; `--uninstall` removes the links.

Rendering needs Chrome, Chromium or Edge. Mermaid rendering loads Mermaid from cdn.jsdelivr.net.

## Use

Ask for a diagram the usual way ("add an architecture diagram to the README", "draw why this race happens", "구조도 그려줘"), or say "use figure".

## Testing

```bash
python3 scripts/check_skills.py
claude plugin eval . --scaffold --allow-tools Bash Write Edit --runs 3 --judge-model sonnet
```

The cases in `evals/`:

- `architecture-no-invented-parts`: a README diagram of an order service with an unused Redis module and an outbox worker. Passes when the cache is left out, the asynchronous hop is shown and arrows are labelled.
- `race-sequence`: why a customer can hold more than 4 seats. Passes when the diagram shows concurrent requests reading the count before either writes, with the check outside the lock.
- `standalone-svg-dark-mode`: a before/after SVG for a pull request. Passes when the file stays readable in dark mode as an image.

### Blind comparison

Figure was compared with the same agent working without it, on tasks a reviewer would recognise: an incident page for duplicate emails, a page support staff use to answer "why does this customer see the feature?", a README section on why a setting is ignored, a page explaining a dashboard gap to non-engineers, and a slide for an all-hands talk. Each task was done once with the skill and once without, in separate sessions on small fictional repositories. The pages were screenshotted on a laptop, a 390 px phone and in dark mode, labelled A and B at random, and judged by four graders that did not know which was which: two Claude agents and two GPT-6.3-Astra agents (low reasoning effort), each reading the tasks in a different order. Graders scored correctness against the source, whether the reader gets the point, fit for the reader and venue, and figure quality, then picked a winner.

| Round | Figure wins | Losses |
|---|---|---|
| Five new tasks, first try | 12 | 8 |
| The three tasks it lost, after one round of fixes | 5 | 7 |
| The two still lost, after a second round of fixes | 7 | 1 |
| A real open-source RFC (ExtendDB's TiDB backend): diagrams in the RFC, and a page for the maintainers' decision meeting | 0 | 8 |
| The same two tasks, after one round of fixes | 8 | 0 |
| Held out, after those fixes: ExtendDB's HTTP server design doc, diagrams in the doc for new contributors, and a page for operators on where a request can be rejected | 6 | 1, and 1 tie |
| Held out: Sky Omega's ADR-002 on documentation and tutorials, diagrams in the ADR and a start-here page for newcomers | 7 | 1 |

What lost the first time, and what changed: a timeout race drawn as a sequence without a time scale (now a timeline on a time scale), a README matrix where one traced setting answered faster (now one setting traced through every source), and a talk slide with small, dense text (now `render.py --talk` fails text under 20 px at 1920 wide).

The RFC round mattered most: on a large real repository the first version lost every verdict. The baseline drew a responsibility map of who does each job before and after, and found behaviour the RFC changes without saying so in the code; the skill now asks for both, and keeps a proposal's open questions open. On the held-out design doc, which no longer matches the code, the baseline drew the doc's middleware layers that the server does not have; figure drew the code and marked where the doc is out of date, and won all four verdicts there.

Limits: the graders are models, not people; most tasks and repositories are small and were written for the test; after the fixes, those tasks no longer count as unseen. The four graders agreed on only five of the ten task results in the first three rounds, so a single task result says little.

## Related

- [Brief](https://github.com/kpiljoong/brief): writing skills for any reader, from the words of a page to a slide deck.
- [folio](https://github.com/kpiljoong/folio): turns material and a purpose into the whole set for one reader and venue, with figure for its diagrams and Brief for its words.

## License

MIT

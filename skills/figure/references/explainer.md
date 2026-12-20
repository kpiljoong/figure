# Explainer pages

An explainer is one self-contained HTML file built from `assets/explainer.html`. You write a JSON spec; the kit in the file lays the figure out, draws it, and builds the page around it: the claim as a headline, the figure, step controls, the text for each step, the caption and the sources. No libraries, no network.

## Start

1. Copy `assets/explainer.html` to where the page goes. Set `<title>` to the claim.
2. Replace the JSON inside `<script type="application/json" id="figure-spec">`. Leave everything else as it is.
3. Run `render.py` on it (see "Check" below).

## The spec

Common fields:

| Field | What it is |
|---|---|
| `kind` | `flow`, `sequence`, `state`, `compare` or `pipeline`. Pick it from the claim (SKILL.md, step 1). |
| `venue` | Where it will be seen: `page` (default), `doc`, `review`, `talk` or `readme`. It sets the automatic motion and detail. |
| `title` | The claim, as a sentence. |
| `dek` | Two sentences under the title: what the reader is looking at and why it matters. |
| `kicker` | Two to four words above the title, after "Figure N". `number` sets N. |
| `beats` | The steps, in order: `{"title", "text", "code", "mark", "src"}`. |
| `overview` | One or two sentences shown before the first step. |
| `caption` | Under the figure: the claim and what was left out. |
| `sources` | Files and lines, shown at the deep detail level. |
| `sections` | What the reader needs besides the figure: code listings, a table, questions and answers (see below). |
| `tones` | Up to two roles that colour parts, with a legend: `[{"id": "fx", "label": "side effect"}, {"id": "calc", "label": "pure calculation"}]`. A part takes one with `"tone": "fx"`. |
| `settings` | `true` or `false` to show or hide the reader's "Display options". |
| `look`, `motion`, `density` | Only when the request asks for them (see "Motion and detail"). |

**Parts** (`flow`, `state`, `pipeline`, and each side of `compare`):

```json
{"id": "api", "label": "Orders API", "note": "api.py", "kind": "service", "at": [1, 0],
 "key": true, "assumed": false, "detail": "What it does, in one or two sentences.", "src": "api.py:12"}
```

- `at` is `[column, row]` on a grid. The kit sizes each column and row to its contents and leaves room for the labels between them, so do not give pixel positions. Reading order is left to right, then down. On a phone a wide figure is turned on its side automatically.
- `kind` sets the shape: `service` (box), `store` (cylinder), `queue` (box with slots), `external` (double border: not yours), `person` (rounded), `code` (monospace label: a function or file), `step` (stage of a pipeline), `state` (rounded; `"end": true` adds an inner ring).
- `tone` colours a part by the role the claim turns on (see `tones`); use it instead of `key` when the claim is about two kinds of part, such as effects against calculations.
- `key: true` on the one or two parts the claim is about. `assumed: true` for what you could not confirm: it is drawn dotted and tagged.
- `label` one to four words; `note` the file, the technology or a number.

**Links**: `{"from", "to", "label", "style", "beat", "key", "via"}`.

- `style`: `call` (solid, default), `async` (dashed: queues, polling, "later"), `reply` (dotted: a response).
- `beat`: the step number, or a list of them, in which this link happens. Parts touched by a lit link light with it, so tag the links and leave parts alone unless a part acts on its own.
- A link and its reverse between the same two parts are drawn side by side automatically.
- `via` changes the route between parts in different rows and columns: by default it leaves sideways and turns once near the source; `"hv"` and `"vh"` make one L-shaped turn; `"vhv"` leaves from the top or bottom.

**Groups**: `{"label", "around": [ids], "key", "beat"}`: a boundary such as a transaction, a lock, a process or a network. The label sits on the line.

### `sequence`

```json
"actors":   [{"id": "a", "label": "Request A", "kind": "person"}, ...],
"messages": [{"from": "a", "to": "svc", "label": "hold B1 B2 B3", "beat": 1},
             {"from": "st", "to": "svc", "label": "0", "style": "reply", "beat": 2},
             {"note": "both pass: 0 + 3 <= 4", "over": ["svc"], "beat": 3, "key": true}],
"spans":    [{"label": "no lock", "from": 2, "to": 5, "key": true}]
```

Time runs down. `spans` box the messages from index `from` to index `to`, to show what a lock or a transaction covers. That is often the whole point, so mark it `key`. A note is a row of its own.

### `state`

Parts are states (`kind` defaults to box; use `"state"`), links are transitions labelled with their event, and `"start": "id"` draws the entry arrow. Tapping a state lights only the transitions leaving it.

### `compare`

```json
"sides": [
  {"name": "Before", "parts": [...], "links": [...], "groups": [...], "text": "...", "code": "...", "src": "..."},
  {"name": "After",  "parts": [...], "links": [...]}
]
```

Use the same `id` for the same thing on both sides. Keep every part the claim names on both sides, side effects included (a file read, a write, a clock); fold only what the claim does not turn on, and never drop a part to make the figure fit a phone. For `review` the sides are shown next to each other (stacked when they do not fit); elsewhere the reader switches between them. A part that keeps its `at` stays in place, so the eye sees only what changed. The kit marks parts that were added, moved or renamed, and lists the changes.

### `pipeline`

Like `flow`. Mark the main path's links `key`; motion runs along them in their order.

## Sections: what the reader needs besides the figure

Shown after the steps, in order. Each has a `title`, an optional `text`, and one or more of:

```json
"sections": [
  {"title": "The code", "listings": [{"src": "service.py:35-48", "code": "def hold(...):\n    ...", "mark": ["holds_for(", "> MAX_HELD_SEATS"]}]},
  {"title": "Before and after", "pair": [{"name": "Before", "src": "invoices.py@HEAD:7-32", "code": "..."}, {"name": "After", "src": "invoices.py:40-56", "code": "..."}]},
  {"title": "What a customer can do", "table": {"head": ["The hold is", "Confirm", "Release"], "rows": [["Held", "Books every seat", "Frees the seats"]]}},
  {"title": "Questions support gets", "faq": [{"q": "Can a hold be extended?", "a": "No. After 10 minutes the seats are free for anyone."}]}
]
```

- `listings` and `pair` copy code exactly from the source: whole functions, not single lines. `mark` is a string or a list; an item can be `{"text": "...", "tone": "calc"}` to highlight it in that tone's colour, so the code matches the figure. When `src` names a start line (`service.py:35-48`), the lines are numbered from it, so `src` must match the code exactly.
- `"detail": "deep"` on a section shows it only at the deep level.
- Pick sections from the reader (SKILL.md, step 1): reviewers get listings or a pair and how you confirmed the claim; non-engineers get a table and questions, in their words, with no file names; newcomers get the traps.

## Motion and detail

The kit picks both from `kind` and `venue`, so leave `motion` and `density` out unless the request says otherwise ("no animation", "just the picture", "with the code").

| kind | motion by default | what moves |
|---|---|---|
| flow | still | nothing; tap a part to trace its links; "Walk through it" plays the beats |
| sequence | play | the steps play once, then wait; a pulse runs along each step's messages |
| state | still | nothing; tap a state to see where it can go |
| compare | steps | parts slide between the sides when the reader switches |
| pipeline | live | a pulse keeps running along the key path |

| venue | detail by default |
|---|---|
| readme, talk | brief: the figure, step titles and the caption |
| page, doc | standard: plus each step's text and part details |
| review | deep: plus code, source lines and the sources list |

`talk` also steps instead of playing, grows the figure to the width of the screen and offers full screen. On a phone the figure is drawn with larger text and fitted to the width; no text is hidden. A figure that still does not fit needs a sideways swipe, and `render.py` reports that: an error for `page` and `doc`, which are read on phones, and a warning for `review`, `talk` and `readme`, where the full figure matters more. Use at most two columns for a phone. The reader can change look, motion and detail under "Display options" at the bottom (shown for `page` and `review`; for `doc`, `talk` and `readme` only with `"settings": true`), or with `?look=sketch`, `?motion=still`, `?density=deep` in the address. Readers who ask their system for less motion get no motion at all.

`look` is `editorial` (default: paper, ink, one accent, figure numbers) or `sketch` (hand-drawn lines and lettering, for a whiteboard feel). Use `sketch` when the request asks for a rough or informal figure.

## Writing the steps

- **One event per step,** in the order it happens. Three to seven steps; more means the figure is doing two jobs.
- **The step title is a sentence** that says what happens ("Both read the count without the lock"), not a label ("Read").
- **`text`**: one or two sentences: what happens and why it matters for the claim.
- **`code`** is copied from the source, with its file and line in `src`. Put the part that matters in `mark` (a string or a list) and it is highlighted. For reviewers, give the whole statement the step is about, and put the complete functions in a `listings` section.
- **The last step shows the claim:** the outcome the title promised ("c1 now holds 6").

## README and other places that show only images

Write the spec as usual, then export the figure:

```bash
python3 <skill>/scripts/render.py page.html --svg docs/figure.svg
```

The SVG carries the same look, switches with the reader's system light or dark mode, and lets a slow dash run along the key links only. `figure.light.svg` and `figure.dark.svg` are written beside it with fixed colours. On GitHub use them, so the figure follows the reader's GitHub theme:

```html
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figure.dark.svg">
  <img alt="The claim, in one sentence" src="docs/figure.light.svg">
</picture>
```

A `compare` page exports as one figure with every side, next to each other when they fit in 770 px and stacked otherwise, so a PR shows before and after in one image.

GitHub shows a README in a column about 770 px wide and scales a wider SVG down, text included. `--svg` measures the export at 770 px, so an error there means the reader gets text under 11 px. Make the figure narrower, not the text smaller: three columns at most, top to bottom for a lifecycle, notes moved into the caption or the README text. When readers ask what happens when something fails, put every outcome on the figure with its timing ("retry after 1 min, 5 min, 30 min, 2 h") and say which responses lead to which.

Commit the page too and link to it when the mechanism needs steps.

## Check

`render.py page.html` measures every step (or every side) on a laptop and on a 390 px phone, then photographs each step in light mode, the first view in dark mode, and the phone view. Look at them in order as a stranger: does each step light only what its text talks about, and does the phone view read without zooming?

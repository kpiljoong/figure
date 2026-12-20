# Mermaid that renders

Read this before writing Mermaid.

## Use what GitHub renders

GitHub runs a Mermaid version that lags the latest release. Use `flowchart`, `sequenceDiagram`, `stateDiagram-v2`, `erDiagram`, `classDiagram` and `gantt`. Avoid `-beta` diagram types and newer syntax unless you have checked that the destination renders them. Write `flowchart`, not `graph`.

## Syntax traps

- **Quote labels** that contain anything other than letters, digits and spaces: `A["save (retry 3x)"]`, `A -->|"POST /hold"| B`.
- **Avoid `end` as a node id.** It closes a subgraph; use `End` or `done`.
- **Put a space before `o` and `x` ids:** `A --- oB` makes a circle edge. Write `A --- B` with ids that do not start with `o` or `x` after a link, or add a space.
- **Labels that start like Markdown** (`1. Request`, `- step`, `* note`) are parsed as Markdown lists and render as "Unsupported markdown". Write `Step 1: request` or quote and escape the dot: `"1\. Request"`.
- **Line breaks** in labels: `<br>`. Keep them rare; split the node instead.
- **Escape `;` and `#`** in sequence messages as `#59;` and `#35;`.
- **Comments** start with `%%`.

## Diagram by diagram

**Flowchart.** Set the direction (`flowchart LR` or `flowchart TB`). Label edges: `A -->|writes order| B`. Use `subgraph lock ["store lock"] ... end` for boundaries. A `direction` inside a subgraph is ignored once its nodes link outside it. Use one shape per kind: `[service]`, `[(store)]`, `([external])`, `{{decision}}`.

**Sequence.** Use `participant S as Service` aliases with short names. Show concurrency with `par ... and ... end`, and alternatives with `alt ... else ... end`. Use `loop` and `critical` where they fit, and `Note over A,B: text` for what the reader must notice. `autonumber` helps when the reply refers to steps. Use this kind for races: the interleaving is the claim.

**State.** `stateDiagram-v2`, `[*] --> Held`, `Held --> Booked: confirm`, `Held --> [*]: expires after 10 min`. Draw every transition the code allows, including the ones that fail, if dead ends are the point.

**ER.** `erDiagram`, `CUSTOMER ||--o{ BOOKING : makes`. Show only the fields the claim needs.

## Highlight that survives dark mode

Light fills with dark text vanish or glare in dark themes. Mark the important part with the outline:

```
classDef hot stroke:#e6261f,stroke-width:3px
class check hot
```

If you must fill, set the text colour too: `classDef hot fill:#e6261f,color:#ffffff,stroke:#e6261f`.

## Size

GitHub fits a diagram to the README column, about 770 px, and scales a wider one down until its text is unreadable. `render.py` measures this. A sequence diagram grows by about 200 px for each participant, so about four participants fit: merge participants the claim does not separate. Long labels make wide nodes. Past about 12 nodes, split the figure or switch the direction.

## Sources

Put the source of each part in a comment next to it, so a reviewer can check it and the next editor can update it: `%% service.py:42 hold() counts held seats`.

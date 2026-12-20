# Hand-written SVG

Read this before writing an SVG by hand.

## Where it lives decides how it gets colour

- **Inline in an HTML page** (`<svg>` inside the page): use `currentColor` for strokes, text and arrowheads. They inherit the page's text colour in light and dark themes.
- **A standalone `.svg` file** shown with `<img>` or Markdown `![...](x.svg)`, such as in a README: page CSS and `currentColor` do not reach it, and `currentColor` falls back to black, which disappears on a dark background. Put the colours in a `<style>` inside the file and switch them with a media query:

```svg
<style>
  .ink { fill: #1f2328; stroke: #1f2328 }
  .bg  { fill: #ffffff }
  @media (prefers-color-scheme: dark) {
    .ink { fill: #e6edf3; stroke: #e6edf3 }
    .bg  { fill: #0d1117 }
  }
</style>
```

GitHub strips `<script>` and `<foreignObject>`; keep the file to shapes, text and `<style>`. CSS animation inside that `<style>` does run in an `<img>`.

## The look

For a figure the explainer kit can describe (parts, links, steps), do not draw it by hand: write the spec and export it with `render.py page.html --svg out.svg`. Draw by hand only what the kit cannot lay out, and then match it: paper `#fbfaf6` / `#141416`, ink `#1c1b1f` / `#eceae4`, secondary text `#5d5a54` / `#a8a59d`, hairlines `#cbc5b8` / `#47443e`, one accent `#c2410c` / `#ff8f57` (light / dark), 1.3 px strokes, square or barely rounded corners, shape for the kind of thing rather than colour, open chevron arrowheads, and labels on a paper-coloured backing.

If something moves, it is the one path the claim is about, and it stops for readers who ask for less motion:

```svg
<style>
  .flow { stroke-dasharray: 7 7; animation: flow 1.4s linear infinite }
  @keyframes flow { to { stroke-dashoffset: -28 } }
  @media (prefers-reduced-motion: reduce) { .flow { animation: none } }
</style>
```

## Skeleton

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 420" width="960" height="420"
     role="img" aria-label="The seat limit is checked outside the lock, so concurrent holds all pass"
     font-family="system-ui, -apple-system, 'Segoe UI', 'Noto Sans', 'Apple SD Gothic Neo', sans-serif">
  <title>The seat limit is checked outside the lock, so concurrent holds all pass</title>
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">
      <path class="ink" d="M0 0L10 5L0 10z"/>
    </marker>
  </defs>
  <!-- shapes, then arrows with marker-end="url(#arrow)", then labels -->
</svg>
```

- Give a standalone file `width` and `height` as well as `viewBox`. Without them some viewers draw it at 300 x 150.
- Give the arrowhead the same colour class as the lines (`class="ink"` above), so it switches with them.
- Text: 12 to 14 px for labels and 16 to 20 px for panel titles, at the size it will be shown. Use `text-anchor="middle"` to centre text, and keep labels to a few words.

## Layout that reads as deliberate

- **Sketch it in ASCII first,** with rows and columns, then turn the columns and rows into coordinates.
- **Leave room for labels.** The gap between two boxes is at least the width of the label on the arrow between them plus 20 px. Estimate about 7 px per Latin character and 13 px per Korean, Chinese or Japanese character at 12 px. Keep rows at least 56 px apart when arrows between them carry labels.
- **Keep text lines to about 18 characters inside a box;** use a second `<tspan>` line rather than a wider box.
- **Arrows attach at the middle of the facing sides** of the two boxes.
- **A label over a line** gets a halo so it stays readable: `paint-order="stroke"` with a stroke in the background colour, 3 to 4 px wide.

- **Use a grid.** Pick a column width and a row height, and put every box on them. Equal gaps and shared baselines do most of the work.
- **Side by side:** draw one panel, then repeat it with `<g transform="translate(X 0)">`, so every part sits in the same place in both. Change only what differs.
- **Boundaries** (a lock, a network, a trust zone, a process) are dashed rectangles with a small label in their top-left corner. Whether a step sits inside or outside the line is often the whole point.
- **Accent:** colour one element, the one the claim is about, with a hue that reads on both grounds (for example #e6261f, #0a5cff or #00a05a). Everything else uses the ink colour.
- **Arrows** run straight or with right-angle bends. Put the label above the middle of the line, not on top of it.
- Keep path data short. If a drawing needs long decorative paths, it needs a drawing tool, not hand-written SVG.

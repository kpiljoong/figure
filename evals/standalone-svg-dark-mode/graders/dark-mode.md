---
type: llm
weight: 2
---

Judge docs/refactor.svg as a standalone file shown through an <img> tag, where page CSS does not reach it and `currentColor` falls back to black.

Pass only if all hold:
1. Text and lines stay readable on a dark background: the file either sets its colours in an internal <style> with `@media (prefers-color-scheme: dark)`, or draws its own opaque background behind everything. Relying on `currentColor` or on unset fills (black by default) with a transparent background fails.
2. The file has `width` and `height` attributes or a `viewBox` together with them, so it does not shrink to 300 x 150.
3. The figure compares before and after: one `process()` doing parsing, pricing, tax, formatting and output, against small pure functions (line amount, net total, tax, formatting) called by a `process()` that keeps the file reading, the clock, TOTALS and printing.
4. It contains no <script> or <foreignObject>.

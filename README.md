# Tandem Flow Studio

A browser-based flow chart creator and site-map editor built for the Tandem
site-map project. Obsidian-dark theme, fully client-side, no backend, no CDN,
no build step, no API keys.

> Formerly *Webflow Studio* / `Webflow-Studio-V1`. Renamed to Tandem Flow Studio.

## Features

- **Flow chart creator** — rect, circle, diamond, hex, ellipse and parallelogram
  shapes, edges with arrowheads, text labels, freehand annotation
- **Old Flow / New Flow built in** — the canonical Tandem site maps, seeded from
  `source-md/*.mmd`, as fully **editable** projects
- **Edit / View toggle** — View mode hides the tools and locks every field
- **Properties panel** — label, shape, colour, stroke, font, position, size,
  layer and a per-node markdown note
- **Layers** — show/hide, lock/unlock, rename, delete, reassign
- **Undo / redo** — 50-step history
- **Minimap** — thumbnail with a live viewport box
- **Auto-layout** — D3-force spacing
- **Export** — PNG, JPEG, PDF, JSON; full backup/restore of every project + vault
- **Dashboard** — hero cards with live node/section/edge counts, chart list with
  rename/duplicate/export/delete, drag-and-drop reorder, JSON import
- **Vault** — Obsidian-style notes: folders, tags, search, `[[wikilinks]]`,
  `> [!callouts]`, `==highlights==`, task lists
- **In-app modals** — no browser `prompt()`/`confirm()` anywhere; destructive
  actions double-confirm
- **Responsive** — desktop, tablet, mobile
- **Local-first** — everything in `localStorage`, JSON export for portability

## Run locally

```bash
python3 -m http.server 8000
# then open http://127.0.0.1:8000/
```

Any static file server works. Opening `index.html` straight off the filesystem
will not work — browsers block `localStorage` on `file://` origins.

## Deploy to GitHub Pages

1. Create a repository and upload these files to `main`.
2. **Settings → Pages → Source → GitHub Actions**.
3. `.github/workflows/deploy.yml` publishes on every push to `main`.

## Tests

Two suites, executed against the **real application code** in headless Chrome.
Each suite runs its assertions twice per browser launch, and the runner launches
each suite twice — delivery requires 2/2.

```bash
python3 tests/run-tests.py            # both suites
python3 tests/run-tests.py backend    # test 1 only
python3 tests/run-tests.py frontend   # test 2 only
```

| Suite | Covers |
|---|---|
| `tests/backend.html` | data model, `_builtIn` conversion, CRUD, registry, stats, prefs, backup/restore round-trip, import formats |
| `tests/frontend.html` | dashboard, studio canvas, tools, undo/redo, layers, pinned notes, view mode, zoom, minimap, vault, markdown |

Requires Google Chrome. No Node, no npm, no network access. The test pages POST
their results to the runner, so completion is deterministic rather than timed.
Both pages also run standalone — open `tests/backend.html` through the local
server and read the on-page log.

## Stack

| Component | Technology |
|---|---|
| Rendering | D3.js v7 — SVG, zoom, force simulation |
| Markdown | Marked.js |
| PDF / image export | jsPDF + html2canvas |
| Storage | Browser `localStorage` |
| Hosting | GitHub Pages (static) |

All four libraries are vendored under `assets/vendor/`.

## Layout

```
index.html              Dashboard
studio.html             Flow chart editor
vault.html              Notes vault
assets/css/styles.css   Obsidian-dark theme
assets/js/
  storage.js            Data model, localStorage, import/export
  canvas.js             SVG render, D3-zoom, hit testing, auto-layout
  tools.js              Select / Shape / Edge / Text / Freehand
  panels.js             Properties + Layers
  studio.js             Editor controller, History, Exporter, minimap
  dashboard.js          Project list + CRUD
  vault.js              Folders, tags, search, Obsidian markdown
  ui.js                 In-app modals
  data-old.js           window.TANDEM_OLD_FLOW  (42 nodes, 8 sections, 57 edges)
  data-new.js           window.TANDEM_NEW_FLOW  (34 nodes, 8 sections, 42 edges)
source-md/              Canonical mermaid sources
tests/                  Chrome-driven test suites + runner
```

## Keyboard shortcuts

| Key | Action |
|---|---|
| V | Select | 
| R | Rectangle |
| C | Circle |
| E | Edge / connect |
| T | Text |
| P | Pen / freehand |
| Del | Delete selected |
| Ctrl+Z / Ctrl+Y | Undo / redo |
| Ctrl+A | Select all |
| Esc | Deselect |
| ? | Show shortcuts |

## Data model

```javascript
// localStorage: tfs-projects, tfs-project-<id>, tfs-prefs,
//               tfs-vault-notes, tfs-vault-folders
{
  id, name, created, modified, readonly,
  viewport: { x, y, zoom },
  layers:  [{ id, name, visible, locked, colour, order }],
  objects: [{ id, type, x, y, w, h, label, section, style, layerId, note }],
  edges:   [{ id, source, target, label, style, layerId }]
}
```

Source flows use a flat shape — `sections`, `nodes` (each carrying a `section`
id) and `edges` as `["from", "to"]` arrays. `storage.js::_builtIn()` converts
that into the project model above; `tests/backend.html` guards the conversion.

## Changelog

### v6 — Tandem Flow Studio
- Renamed from Webflow Studio
- Vault: tags now refresh in the sidebar as you type (previously stale until an
  unrelated redraw)
- Minimap: viewport box actually draws (was a no-op — a CSS variable assigned to
  a Canvas2D context, with no `stroke()` call), and the bitmap now matches its
  CSS box instead of being stretched
- Chrome-driven test suites that exercise the real app, replacing source-text
  grep checks

### v5
- Flow chart creator, properties panel, layers, undo/redo, minimap,
  dashboard, vault, edit/view toggle, auto-layout, mobile responsive

### v4
- D3-force graph viewer with Obsidian theme, colour picker, export

### v3
- vis-network viewer, green theme, pinned notes

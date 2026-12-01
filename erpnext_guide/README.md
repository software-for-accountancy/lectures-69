# ERPNext guide pipeline

Screenshots for the LaTeX guide are captured automatically from the dev site
`sfa_temp` (bench at `~/erp`), so they can be regenerated whenever ERPNext changes.

```
_transciptions/*.txt ──► erpnext_guide/outline/TNN_topic.md ──► erpnext_guide/capture/TNN_topic.py ──► erpnext_latex/TNN_topic/
     (last year's class)        (steps, reviewed)          (Playwright script)            img/*.png + captions.tex
                                                                                          NN_topic.tex
```

## Run a chapter

```bash
uv run erpnext_guide/capture/T03_purchase.py                  # restore START, capture all, checkpoint T03_C01..C08
uv run erpnext_guide/capture/T03_purchase.py --from 5         # restore T03_C04_*, run sections 5..end
uv run erpnext_guide/capture/T03_purchase.py --no-restore     # run on the current site, save nothing
GUIDE_STYLE=spot uv run erpnext_guide/capture/T03_purchase.py # dimmed variant → img-spot/ (no checkpoints)
```

If a step fails, the script stops and saves `img/_FAILED.png` — usually a
button or field changed in a new ERPNext version.

Build the PDF from the chapter folder: `cd erpnext_latex/T03_purchase && latexmk -pdf T03_purchase.tex`.

## Snapshots

Snapshots live in `erpnext_backup/` and are named `T<topic>_C<checkpoint>_<name>`.
A chapter saves one checkpoint after each section; its last checkpoint is the
start of the next topic.

```
T00_C01_fresh → T03_C01_supplier → … → T03_C08_partial_and_rejected → T04_C01_… → …
```

A full run of a topic first deletes that topic's old checkpoints, so the
numbering always matches the sections in the script.

```bash
uv run erpnext_guide/snap.py list
uv run erpnext_guide/snap.py save <name>
uv run erpnext_guide/snap.py restore <name>     # ~20 s; uses the site's DB user, no root needed
```

## Files

| Path | What |
|---|---|
| `erpnext_guide/capture/erpguide.py` | Playwright helpers: login, fields, link/grid input, save/submit, menus, annotated `shot()` |
| `erpnext_guide/capture/TNN_*.py` | One script per chapter; each `shot()` has a stable name and the figure caption |
| `erpnext_guide/assets/` | Files uploaded during capture (e.g. a sample supplier invoice PDF) |
| `erpnext_latex/guide.sty` | `\shot{name}`, `\badge{n}`, `\menu{A > B}` |
| `erpnext_latex/TNN_*/img/captions.tex` | Generated — captions for `\shot` |

## Adding a chapter

1. Write `erpnext_guide/outline/TNN_topic.md` from the transcript; check field and button
   names against `~/erp/apps/erpnext`.
2. Copy `T03_purchase.py`; set `TOPIC` and set `START` to the last checkpoint
   of the previous topic (`uv run erpnext_guide/snap.py list`).
3. Develop section by section with `--from N`.
4. Write `erpnext_latex/TNN_topic/TNN_topic.tex` using `\shot{name}`.

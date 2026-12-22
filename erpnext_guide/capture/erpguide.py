"""Helpers for driving ERPNext (Frappe v16 desk) with Playwright and taking
annotated screenshots for the LaTeX guide.

Typical use in a chapter script:

    with Guide("T03_purchase") as g:
        g.goto("/app/supplier/new")
        g.set_value("supplier_name", "Pen Factory")
        g.shot("supplier-new", [g.field("supplier_name")], caption="...")
        g.save()

Every `shot()` writes a PNG into erpnext_latex/<chapter>/img/ and records its
caption in img/manifest.json so the .tex file and the images stay in sync.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from playwright.sync_api import Locator, Page, sync_playwright

ROOT = Path(__file__).resolve().parents[2]

BASE_URL = os.environ.get("ERP_URL", "http://localhost:8000")
SITE = os.environ.get("ERP_SITE", "sfa_temp")
USER = os.environ.get("ERP_USER", "erp_admin@cmu.com")
PASSWORD = os.environ.get("ERP_PASSWORD", "user@1234")

# "box": red outline + numbered badge. "spot": same, plus dims everything else.
STYLE = os.environ.get("GUIDE_STYLE", "box")

VIEWPORT = {"width": 1440, "height": 900}
SCALE = 2  # device pixel ratio → crisp images in the PDF

ACCENT = "#e11d48"

# Trimming of "main"/"full" crops: keep this much below the lowest mark,
# but never make the image shorter than TRIM_MIN_H (CSS px).
TRIM_MARGIN = 140
TRIM_MIN_H = 420

# CSS injected into every page: hide distractions, stop animations.
CLEAN_CSS = """
*, *::before, *::after { transition: none !important; animation: none !important; caret-color: transparent !important; }
.desk-alert, .alert-container, #alert-container, .es-toast-container { display: none !important; }
"""

# Overlay drawing, run inside the page. Boxes are viewport coordinates.
ANNOTATE_JS = """
([items, style, accent]) => {
  document.getElementById('guide-ann')?.remove();
  const W = window.innerWidth, H = window.innerHeight, NS = 'http://www.w3.org/2000/svg';
  const svg = document.createElementNS(NS, 'svg');
  svg.id = 'guide-ann';
  svg.setAttribute('width', W); svg.setAttribute('height', H);
  svg.style.cssText = 'position:fixed;left:0;top:0;z-index:2147483647;pointer-events:none';
  if (style === 'spot') {
    let d = `M0 0H${W}V${H}H0Z`;
    for (const it of items) {
      const pad = it.pad;
      const x = it.x - pad, y = it.y - pad, w = it.w + 2*pad, h = it.h + 2*pad, r = 6;
      d += `M${x+r} ${y}H${x+w-r}Q${x+w} ${y} ${x+w} ${y+r}V${y+h-r}Q${x+w} ${y+h} ${x+w-r} ${y+h}H${x+r}Q${x} ${y+h} ${x} ${y+h-r}V${y+r}Q${x} ${y} ${x+r} ${y}Z`;
    }
    const p = document.createElementNS(NS, 'path');
    p.setAttribute('d', d); p.setAttribute('fill-rule', 'evenodd');
    p.setAttribute('fill', 'rgba(15,23,42,0.45)');
    svg.appendChild(p);
  }
  for (const it of items) {
    const pad = it.pad;
    const r = document.createElementNS(NS, 'rect');
    r.setAttribute('x', it.x - pad); r.setAttribute('y', it.y - pad);
    r.setAttribute('width', it.w + 2*pad); r.setAttribute('height', it.h + 2*pad);
    r.setAttribute('rx', 6); r.setAttribute('fill', 'none');
    r.setAttribute('stroke', accent); r.setAttribute('stroke-width', 2.5);
    svg.appendChild(r);
    if (it.label) {
      // badge sits on the top-left corner, nudged inside the viewport
      const R = 11;
      let cx = Math.max(R + 2, it.x - pad), cy = Math.max(R + 2, it.y - pad);
      const c = document.createElementNS(NS, 'circle');
      c.setAttribute('cx', cx); c.setAttribute('cy', cy); c.setAttribute('r', R);
      c.setAttribute('fill', accent); c.setAttribute('stroke', 'white'); c.setAttribute('stroke-width', 2);
      svg.appendChild(c);
      const t = document.createElementNS(NS, 'text');
      t.setAttribute('x', cx); t.setAttribute('y', cy + 4.5);
      t.setAttribute('text-anchor', 'middle');
      t.setAttribute('font', '700 13px system-ui, sans-serif');
      t.setAttribute('font-weight', '700'); t.setAttribute('font-size', '13');
      t.setAttribute('font-family', 'system-ui, sans-serif');
      t.setAttribute('fill', 'white'); t.textContent = it.label;
      svg.appendChild(t);
    }
    if (it.note) {
      // note pill placed to the right of the box (or left if no room)
      const g = document.createElementNS(NS, 'g');
      const t = document.createElementNS(NS, 'text');
      t.setAttribute('font-size', '13'); t.setAttribute('font-weight', '600');
      t.setAttribute('font-family', 'system-ui, sans-serif'); t.setAttribute('fill', 'white');
      t.textContent = it.note;
      g.appendChild(t); svg.appendChild(g);
      const tw = t.getBBox().width, ph = 24, pw = tw + 16;
      let px = it.x + it.w + pad + 10, py = it.y + it.h / 2 - ph / 2;
      if (px + pw > W - 4) px = Math.max(4, it.x - pad - 10 - pw);
      const bg = document.createElementNS(NS, 'rect');
      bg.setAttribute('x', px); bg.setAttribute('y', py); bg.setAttribute('width', pw);
      bg.setAttribute('height', ph); bg.setAttribute('rx', 12); bg.setAttribute('fill', accent);
      g.insertBefore(bg, t);
      t.setAttribute('x', px + 8); t.setAttribute('y', py + 16.5);
    }
  }
  document.body.appendChild(svg);
}
"""


def _union(boxes):
    boxes = [b for b in boxes if b]
    if not boxes:
        return None
    x0 = min(b["x"] for b in boxes); y0 = min(b["y"] for b in boxes)
    x1 = max(b["x"] + b["width"] for b in boxes); y1 = max(b["y"] + b["height"] for b in boxes)
    return {"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0}


@dataclass
class Mark:
    """One highlighted element: a Locator plus optional badge label and note."""

    target: Locator | list[Locator]  # a list is highlighted as one box around all of them
    label: str | None = None
    note: str | None = None
    pad: int = 4  # gap between element and box; use -1 for adjacent table rows


@dataclass
class Guide:
    chapter: str
    headless: bool = True
    style: str = STYLE
    img_dir: Path = field(init=False)
    manifest: dict = field(default_factory=dict)

    def __post_init__(self):
        self.img_dir = ROOT / "erpnext_latex" / self.chapter / "img"
        if self.style != "box":
            self.img_dir = self.img_dir.parent / f"img-{self.style}"
        self.img_dir.mkdir(parents=True, exist_ok=True)
        # Start from the existing manifest so partial runs (--from N) keep the
        # captions of sections they did not re-run.
        mf = self.img_dir / "manifest.json"
        if mf.exists():
            self.manifest = json.loads(mf.read_text())

    # ── lifecycle ────────────────────────────────────────────────────────────
    def __enter__(self) -> "Guide":
        self._pw = sync_playwright().start()
        self.browser = self._pw.chromium.launch(headless=self.headless)
        self.ctx = self.browser.new_context(
            viewport=VIEWPORT, device_scale_factor=SCALE, locale="en-US", timezone_id="Asia/Bangkok"
        )
        self.ctx.add_init_script(
            f"document.addEventListener('DOMContentLoaded',()=>{{const s=document.createElement('style');"
            f"s.textContent={json.dumps(CLEAN_CSS)};document.head.appendChild(s);}});"
        )
        # The desk shows a "New updates are available" dialog at random moments; close it whenever it appears.
        self.ctx.add_init_script(
            "document.addEventListener('DOMContentLoaded',()=>{new MutationObserver(()=>{"
            "for (const t of document.querySelectorAll('.modal.show .modal-title')) {"
            "  if (t.textContent.includes('New updates are available')) {"
            "    const m = t.closest('.modal'); (m.querySelector('.btn-modal-close') || m).click();"
            "    if (window.cur_dialog && cur_dialog.hide) cur_dialog.hide(); } }"
            "}).observe(document.body,{childList:true,subtree:true,attributes:true,attributeFilter:['class']});});"
        )
        self.login()
        self.page: Page = self.ctx.new_page()
        self.page.set_default_timeout(15000)
        return self

    def __exit__(self, exc_type, *_):
        if exc_type:
            try:
                self.page.screenshot(path=str(self.img_dir / "_FAILED.png"))
                print(f"!! failure screenshot: {self.img_dir / '_FAILED.png'}")
            except Exception:
                pass
        (self.img_dir / "manifest.json").write_text(json.dumps(self.manifest, indent=2))
        write_captions(self.img_dir, self.manifest)
        self.browser.close()
        self._pw.stop()

    def login(self):
        r = self.ctx.request.post(f"{BASE_URL}/api/method/login", data={"usr": USER, "pwd": PASSWORD})
        assert r.ok, f"login failed: {r.status} {r.text()[:200]}"

    # ── navigation / waiting ────────────────────────────────────────────────
    def settle(self, extra_ms: int = 400):
        """Wait until Frappe has no pending requests and no freeze overlay."""
        self.page.wait_for_function(
            "() => window.frappe && frappe.request && frappe.request.ajax_count === 0"
            " && !(frappe.dom && frappe.dom.freeze_count)",
            timeout=20000,
        )
        self.page.wait_for_timeout(extra_ms)

    def goto(self, route: str):
        self.page.goto(f"{BASE_URL}{route}")
        self.page.wait_for_function("() => window.frappe && frappe.boot && frappe.boot.sitename")
        site = self.page.evaluate("frappe.boot.sitename")
        assert site == SITE, f"connected to site {site!r}, expected {SITE!r} — refusing to continue"
        self.settle()
        self.close_update_notice()

    def close_update_notice(self):
        """Close the 'New updates are available' dialog the desk shows once per session."""
        notice = self.page.locator(".modal.show .modal-title").filter(has_text="New updates are available")
        if notice.count():
            self.page.keyboard.press("Escape")
            self.page.wait_for_timeout(400)

    def route(self, route: str):
        """Client-side navigation (no full reload), like clicking a link."""
        self.page.evaluate("r => frappe.set_route(r)", route)
        self.settle()

    def js(self, expr: str, arg=None):
        return self.page.evaluate(expr, arg)

    # ── locators ────────────────────────────────────────────────────────────
    def scope(self) -> Locator:
        """The open dialog if there is one, else the current page."""
        modal = self.page.locator(".modal.show")
        if modal.count():
            return modal.last
        return self.page.locator("body")

    def field(self, fieldname: str) -> Locator:
        return self.scope().locator(f'.frappe-control[data-fieldname="{fieldname}"]:visible').first

    def input(self, fieldname: str) -> Locator:
        return self.field(fieldname).locator("input, textarea, select").first

    def button(self, text: str) -> Locator:
        """A visible button by its exact text (case-insensitive)."""
        rx = re.compile(rf"^\s*{re.escape(text)}\s*$", re.I)
        return self.scope().locator("button:visible, a.btn:visible").filter(has_text=rx).first

    def primary(self) -> Locator:
        return self.page.locator(".page-head:visible .primary-action").first

    def text(self, text: str) -> Locator:
        return self.page.get_by_text(text, exact=True).locator("visible=true").first

    def sidebar(self, label: str) -> Locator:
        return self.page.locator(".body-sidebar .standard-sidebar-item:visible").filter(
            has=self.page.locator(".sidebar-item-label", has_text=re.compile(rf"^\s*{re.escape(label)}\s*$"))
        ).first

    def tab(self, label: str) -> Locator:
        return self.page.locator(".form-tabs:visible .nav-link").filter(
            has_text=re.compile(rf"^\s*{re.escape(label)}\s*$")
        ).first

    def open_tab(self, label: str):
        self.tab(label).click()
        self.settle()

    def reveal(self, fieldname: str) -> Locator:
        """Open the form tab (and collapsed section) that holds `fieldname`, and return the field."""
        if not self.field(fieldname).count():
            for label in self.js("() => [...document.querySelectorAll('.form-tabs .nav-link')]"
                                 ".filter(e => e.offsetParent).map(e => e.innerText.trim())"):
                self.open_tab(label)
                if self.field(fieldname).count():
                    break
        self.js("""f => { const h = cur_frm.fields_dict[f].$wrapper.closest('.form-section').find('.section-head.collapsed');
                          if (h.length) h.click(); }""", fieldname)
        self.settle()
        return self.field(fieldname)

    def dismiss_message(self):
        """Close an informational message dialog (not a confirmation) if one is open."""
        if self.page.locator(".modal.show .modal-content:visible").count():
            self.page.keyboard.press("Escape")
            self.settle()

    def grid(self, table: str) -> Locator:
        return self.field(table)

    def grid_cell(self, table: str, idx: int, fieldname: str) -> Locator:
        return self.field(table).locator(
            f'.grid-row[data-idx="{idx}"] [data-fieldname="{fieldname}"]'
        ).first

    # ── form actions ────────────────────────────────────────────────────────
    def set_value(self, fieldname: str, value):
        inp = self.input(fieldname)
        inp.click()
        inp.fill(str(value))
        inp.press("Tab")
        self.settle(250)

    def set_select(self, fieldname: str, value: str):
        self.input(fieldname).select_option(value)
        self.settle(250)

    def set_check(self, fieldname: str, on: bool = True):
        box = self.input(fieldname)
        if box.is_checked() != on:
            box.click()
        self.settle(250)

    def type_link(self, inp: Locator, value: str):
        """Type into a Link input and wait for the dropdown to show results."""
        inp.click()
        inp.fill("")
        inp.press_sequentially(value, delay=25)
        self.page.wait_for_timeout(700)  # link search is debounced (500 ms)
        self.settle(200)
        return self.dropdown()

    def dropdown(self) -> Locator:
        return self.page.locator(".awesomplete > ul:visible").last

    def dropdown_option(self, text: str) -> Locator:
        return self.dropdown().locator('[role="option"]').filter(has_text=text).first

    def set_link(self, fieldname: str, value: str):
        self.type_link(self.input(fieldname), value)
        self.dropdown_option(value).click()
        self.settle()

    def set_grid(self, table: str, idx: int, fieldname: str, value, link: bool = False):
        cell = self.grid_cell(table, idx, fieldname)
        cell.click()
        inp = cell.locator("input:visible, textarea:visible, select:visible").first
        if link:
            self.type_link(inp, str(value))
            self.dropdown_option(str(value)).click()
        else:
            inp.fill(str(value))
            inp.press("Tab")
        self.settle()

    def save(self):
        self.page.keyboard.press("Control+s")
        self.settle(800)
        self.page.wait_for_function("() => cur_frm && !cur_frm.is_dirty() && !cur_frm.is_new()")

    def submit(self, confirm_shot: str | None = None, caption: str = "", title: str = "Confirm submission"):
        self.primary().filter(has_text="Submit").click()
        yes = self.page.locator(".modal.show button:visible").filter(has_text=re.compile(r"^\s*Yes\s*$")).last
        yes.wait_for()
        if confirm_shot:
            self.shot(confirm_shot, [Mark(yes, "1")], caption=caption, title=title, crop=self.page.locator(".modal.show .modal-content"))
        yes.click()
        self.page.wait_for_function("() => cur_frm && cur_frm.doc.docstatus === 1")
        self.settle(800)

    def open_group(self, group: str):
        """Open a toolbar dropdown such as 'Create', 'View', 'Get Items From'."""
        btn = self.page.locator(".page-head:visible .inner-group-button button, .page-head:visible button").filter(
            has_text=re.compile(rf"^\s*{re.escape(group)}\s*$")
        ).first
        btn.click()
        self.page.wait_for_timeout(300)
        return btn

    def has_button(self, label: str) -> bool:
        return self.page.locator(".page-head:visible button").filter(
            has_text=re.compile(rf"^\s*{re.escape(label)}\s*$")).count() > 0

    def report_row(self, text: str, column: str = "Account") -> list[Locator]:
        """A report row whose <column> cell starts with `text`."""
        col = self.js(
            """c => { const h = [...document.querySelectorAll('.dt-row-header .dt-cell:not(.dt-cell--filter)')]
                       .filter(e => e.getClientRects().length);
                      const m = h.find(e => e.innerText.trim() === c);
                      return m ? m.dataset.colIndex : null; }""", column)
        assert col is not None, f"report column {column!r} not found"
        cell = self.page.locator(f".dt-cell--col-{col} .dt-cell__content").filter(
            has_text=re.compile(rf"^\s*{re.escape(text)}"))
        idx = cell.first.locator("xpath=ancestor::div[contains(@class,'dt-cell')][1]").get_attribute("data-row-index")
        cells = self.page.locator(f".dt-scrollable .dt-cell[data-row-index='{idx}']:visible")
        return [cells.nth(i) for i in range(cells.count())]

    def report_area(self) -> list[Locator]:
        """Crop region for a query report: header, filters and the table."""
        return [self.page.locator(".page-head:visible").first,
                self.page.locator(".dt-scrollable:visible, .datatable:visible").first]

    def group_item(self, label: str) -> Locator:
        """A menu item by its label. v16 menu items may also show a shortcut (e.g. 'Delete  Shift+Ctrl+D'),
        so match the label element when there is one, else the whole item."""
        exact = re.compile(rf"^\s*{re.escape(label)}\s*$")
        items = self.page.locator(".es-menu[role=menu]:visible [role=menuitem], .dropdown-menu.show .dropdown-item:visible")
        by_label = items.filter(has=self.page.locator(".es-menu__label", has_text=exact))
        return by_label.or_(items.filter(has_text=exact)).first

    def status(self) -> Locator:
        return self.page.locator(".page-head:visible .page-indicator-pill").first

    def top(self):
        self.page.evaluate("() => { window.scrollTo(0, 0); document.querySelectorAll('*').forEach(e => { if (e.scrollTop > 0) e.scrollTop = 0; }); }")
        self.page.wait_for_timeout(150)

    def doc(self) -> dict:
        return self.js("() => cur_frm.doc")

    def docname(self) -> str:
        return self.js("() => cur_frm.doc.name")

    # ── screenshots ─────────────────────────────────────────────────────────
    def shot(
        self,
        name: str,
        marks: list[Mark | Locator] | None = None,
        caption: str = "",
        title: str = "",
        crop: Locator | str | None = "main",
        pad: int = 16,
        scroll: bool = True,
        within: Locator | None = None,
    ):
        """Annotate `marks`, screenshot, then remove the overlay.

        crop: "main" = page content without the left sidebar,
              "full" = whole viewport, a Locator = that element's box,
              "marks" = tight box around all marks (+pad).
        """
        marks = [m if isinstance(m, Mark) else Mark(m) for m in (marks or [])]
        if scroll and marks and not isinstance(marks[0].target, list):
            marks[0].target.scroll_into_view_if_needed()
            self.page.wait_for_timeout(150)
        items = []
        for m in marks:
            b = _union([t.bounding_box() for t in (m.target if isinstance(m.target, list) else [m.target])])
            assert b, f"mark for {name!r} is not visible"
            x0, y0, x1, y1 = b["x"], b["y"], b["x"] + b["width"], b["y"] + b["height"]
            lim = within.bounding_box() if within else None
            lim = lim or {"x": 0, "y": 0, "width": self.page.viewport_size["width"], "height": self.page.viewport_size["height"]}
            x0, y0 = max(x0, lim["x"] + 6), max(y0, lim["y"])
            x1, y1 = min(x1, lim["x"] + lim["width"] - 6), min(y1, lim["y"] + lim["height"])
            items.append({"x": x0, "y": y0, "w": x1 - x0, "h": y1 - y0, "label": m.label, "note": m.note, "pad": m.pad})
        self.page.evaluate(ANNOTATE_JS, [items, self.style, ACCENT])

        clip = self._clip(crop, items, pad)
        path = self.img_dir / f"{name}.png"
        self.page.screenshot(path=str(path), clip=clip, animations="disabled")
        self.page.evaluate("() => document.getElementById('guide-ann')?.remove()")
        self.manifest[name] = {"title": title, "caption": caption, "labels": [m.label for m in marks if m.label]}
        print(f"  shot {path.relative_to(ROOT)}")

    def _clip(self, crop, items, pad):
        W, H = self.page.viewport_size["width"], self.page.viewport_size["height"]
        # Full-page crops stop a little below the lowest mark, so figures stay short.
        if items:
            H = min(H, max(TRIM_MIN_H, max(i["y"] + i["h"] for i in items) + TRIM_MARGIN))
        if crop == "full" or crop is None:
            return {"x": 0, "y": 0, "width": W, "height": H}
        if crop == "main":
            sb = self.page.locator(".body-sidebar-container:visible, .body-sidebar:visible").first
            x0 = 0
            if sb.count():
                b = sb.bounding_box()
                x0 = b["x"] + b["width"] if b else 0
            return {"x": x0, "y": 0, "width": W - x0, "height": H}
        if crop == "marks":
            x0 = min(i["x"] for i in items) - pad - 14
            y0 = min(i["y"] for i in items) - pad - 14
            x1 = max(i["x"] + i["w"] for i in items) + pad
            y1 = max(i["y"] + i["h"] for i in items) + pad
        else:
            boxes = [c.bounding_box() for c in (crop if isinstance(crop, (list, tuple)) else [crop])]
            boxes = [b for b in boxes if b]
            x0 = min(b["x"] for b in boxes) - pad
            y0 = min(b["y"] for b in boxes) - pad
            x1 = max(b["x"] + b["width"] for b in boxes) + pad
            y1 = max(b["y"] + b["height"] for b in boxes) + pad
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(W, x1), min(H, y1)
        return {"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0}


def write_captions(img_dir: Path, manifest: dict):
    """captions.tex for the chapter: \\shotcap{name}{caption} (under the picture)
    and \\shottitle{name}{title} (short entry in the list of figures)."""
    lines = ["% generated by erpnext_guide/capture — do not edit"]
    for k, v in manifest.items():
        lines.append(f"\\shotcap{{{k}}}{{{v['caption']}}}")
        if v.get("title"):
            lines.append(f"\\shottitle{{{k}}}{{{v['title']}}}")
    (img_dir / "captions.tex").write_text("\n".join(lines) + "\n")


# ── shared chapter helpers ─────────────────────────────────────────────────────
def first_doc(g: "Guide", doctype: str, **filters) -> str:
    """Name of the oldest document matching the filters (via REST, no page needed)."""
    r = g.ctx.request.get(f"{BASE_URL}/api/resource/{doctype}", params={
        "filters": json.dumps(filters), "order_by": "creation asc", "limit_page_length": 1})
    return r.json()["data"][0]["name"]


def view_ledger(g: "Guide", label: str, name: str, caption: str, rows=(), title: str = "", back: bool = True):
    """Open the ledger report from the current submitted document and shoot it.

    Most documents have View → <label>; Payment Entry has a plain "Ledger" button.
    `rows` are texts of report rows to highlight (numbered in order).
    """
    if g.has_button("View"):
        btn = g.open_group("View")
        item = g.group_item(label)
        g.shot(f"{name}-menu", [Mark(btn, "1"), Mark(item, "2")], title=f"Opening the {label.lower()}",
               caption=f"Open \\textbf{{View}} $\\rightarrow$ \\textbf{{{label}}}.")
    else:
        item = g.page.locator(".page-head:visible button").filter(has_text="Ledger").first
        g.shot(f"{name}-menu", [Mark(item, "1")], title="Opening the ledger", caption="Click \\textbf{Ledger}.")
    item.click()
    g.settle(2000)
    g.page.locator(".dt-row:visible").first.wait_for()
    marks = [Mark(g.report_row(t), str(i), pad=-2) for i, t in enumerate(rows, 1)]
    g.shot(name, marks, caption=caption, title=title, crop=g.report_area(), scroll=False,
           within=g.page.locator(".dt-scrollable:visible").first)
    if back:
        g.page.go_back()
        g.settle()



# ── chapter runner ───────────────────────────────────────────────────────────
def section_slug(fn) -> str:
    """s2b_print → print, s3_purchase_invoice → purchase_invoice"""
    return re.sub(r"^s\d+[a-z]?_", "", fn.__name__)


def run_chapter(topic: int | str, chapter: str, start: str, sections: list, argv: list[str]):
    """Run a chapter's sections and save a checkpoint after each one.

    start: snapshot the chapter begins from (e.g. "T00_C01_fresh").
    argv:  --from N      restore checkpoint N-1 of this topic and run sections N..end
           --no-restore  run on the current site state, save nothing
    Checkpoints are saved only for the default "box" style; other styles just
    re-capture images from the same states.
    """
    import sys as _sys
    _sys.path.insert(0, str(ROOT / "erpnext_guide"))
    import snap

    start_at = int(argv[argv.index("--from") + 1]) if "--from" in argv else 1
    restore = "--no-restore" not in argv
    save = restore and STYLE == "box"

    if restore:
        if start_at == 1:
            if save:
                snap.clear(topic)
            snap.restore(start)
        else:
            snap.restore(snap.checkpoint(topic, start_at - 1))

    with Guide(chapter) as g:
        for i, sec in enumerate(sections, 1):
            if i < start_at:
                continue
            print(f"== {i}. {sec.__name__}")
            sec(g)
            if save:
                snap.save(snap.name(topic, i, section_slug(sec)), overwrite=True)

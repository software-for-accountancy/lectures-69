"""Chapter 04b — Taxes, charges, POS and cost centers. Captures every screenshot used in
erpnext_latex/T04b_taxes_pos/T04b_taxes_pos.tex.

    uv run erpnext_guide/capture/T04b_taxes_pos.py              # restore START, capture, checkpoint T04b_C01..
    uv run erpnext_guide/capture/T04b_taxes_pos.py --from 5     # restore T04b_C04_*, run sections 5..end
    uv run erpnext_guide/capture/T04b_taxes_pos.py --no-restore # capture on the current site state, save nothing
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from erpguide import BASE_URL, USER, Guide, Mark, run_chapter, view_ledger  # noqa: E402

TOPIC = "04b"
START = "T04a_C08_return"  # last checkpoint of Chapter 04a

CUSTOMER = "Pen Shop"
SUPPLIER = "Pen Factory"
TAX = "Thailand Tax"           # matches 'Thailand Tax - IE' (sales and purchase templates)
WHT_ACCOUNT = "WHT Payable"
WHT_CATEGORY = "WHT 3% Services"
SERVICE_SUPPLIER = "Clean Co."
SERVICE_ITEM = "Cleaning Service"
WALK_IN = "Walk-in Customer"
POS_PROFILE = "Cashier 1"
DEPT = "Department 1"


# ── helpers ──────────────────────────────────────────────────────────────────
def dock_item(g: Guide, title: str):
    return g.page.locator(f'.dock [title="{title}"]:visible, .dock [aria-label="{title}"]:visible').first


def api_get(g: Guide, doctype: str, filters: list, fields=("name",), order="creation asc") -> list[dict]:
    r = g.ctx.request.get(f"{BASE_URL}/api/resource/{doctype}", params={
        "filters": json.dumps(filters), "fields": json.dumps(list(fields)), "order_by": order,
        "limit_page_length": 100})
    return r.json()["data"]


def today(g: Guide) -> str:
    return g.js("() => frappe.datetime.str_to_user(frappe.datetime.get_today())")


def create_from(g: Guide, label: str, shot: str | None = None, title: str = "", caption: str = ""):
    btn = g.open_group("Create")
    item = g.group_item(label)
    if shot:
        g.shot(shot, [Mark(btn, "1"), Mark(item, "2")], title=title, caption=caption)
    item.click()
    g.settle(1500)


def drop_empty_rows(g: Guide, table: str, key: str):
    """Remove rows whose `key` is empty, via the grid (so Frappe's own bookkeeping stays right)."""
    g.js(f"""() => {{ const t = '{table}';
        (cur_frm.doc[t] || []).filter(r => !r['{key}']).forEach(r => frappe.model.clear_doc(r.doctype, r.name));
        cur_frm.doc[t] = (cur_frm.doc[t] || []).filter(r => r['{key}']);
        cur_frm.doc[t].forEach((r, i) => r.idx = i + 1);
        cur_frm.refresh_field(t); }}""")
    g.settle()


def add_row(g: Guide, table: str):
    g.field(table).locator(".grid-add-row:visible").first.click()
    g.settle()


def grid_select(g: Guide, table: str, idx: int, fieldname: str, value: str):
    cell = g.grid_cell(table, idx, fieldname)
    cell.click()
    cell.locator("select").first.select_option(value)
    g.settle()


def show_field(g: Guide, fieldname: str):
    """Open the form tab that contains `fieldname`."""
    pane = g.js("f => cur_frm.fields_dict[f].$wrapper.closest('.tab-pane').attr('id')", fieldname)
    if pane:
        tab = g.page.locator(f'.form-tabs .nav-link[aria-controls="{pane}"]').first
        if tab.count() and "active" not in (tab.get_attribute("class") or ""):
            tab.click()
            g.settle()
    if not g.field(fieldname).count():  # fallback: try each tab
        for t in g.js("() => [...document.querySelectorAll('.form-tabs .nav-link')].filter(e => e.offsetParent)"
                      ".map(e => e.innerText.trim())"):
            g.open_tab(t)
            g.js("""f => { const h = cur_frm.fields_dict[f].$wrapper.closest('.form-section').find('.section-head.collapsed');
                           if (h.length) h.click(); }""", fieldname)
            g.settle()
            if g.field(fieldname).count():
                break
    # ...and expand its section if it is collapsed.
    g.js("""f => { const h = cur_frm.fields_dict[f].$wrapper.closest('.form-section').find('.section-head.collapsed');
                   if (h.length) h.click(); }""", fieldname)
    g.settle()
    return g.field(fieldname)


def open_section(g: Guide, label: str):
    """Expand a collapsible form section by its heading (e.g. 'Accounting Dimensions')."""
    head = g.page.locator(".section-head:visible").filter(has_text=re.compile(rf"^\s*{re.escape(label)}\s*$")).first
    head.scroll_into_view_if_needed()
    if not g.page.locator(".frappe-control[data-fieldname='cost_center']:visible").count():
        head.click()
        g.settle()
    return head


def row_count(g: Guide, table: str) -> int:
    return g.js(f"() => (cur_frm.doc['{table}'] || []).length")


def fill_items(g: Guide, item: str, qty: float, rate: float, date_field: str | None = None):
    if date_field:
        g.set_value(date_field, today(g))
        g.page.keyboard.press("Escape")
    g.set_grid("items", 1, "item_code", item, link=True)
    g.set_grid("items", 1, "qty", qty)
    g.set_grid("items", 1, "rate", rate)
    g.page.keyboard.press("Escape")
    drop_empty_rows(g, "items", "item_code")


def set_cost_center(g: Guide, cost_center: str, shot=None):
    """Header cost center after the items; check that the item rows follow (they post income/expense)."""
    open_section(g, "Accounting Dimensions")
    g.set_link("cost_center", cost_center)
    g.settle(800)
    rows = g.js("() => cur_frm.doc.items.map(r => r.cost_center)")
    print("   item cost centers after header:", rows)
    if any(not (r or "").startswith(cost_center) for r in rows):
        g.js("""(cc) => Promise.all(cur_frm.doc.items.map(r => frappe.model.set_value(r.doctype, r.name, 'cost_center', cc)))""",
             f"{cost_center} - IE")
        g.settle()
        print("   item cost centers set explicitly")
    if shot:
        shot()


def new_so(g: Guide, item="Pen", qty=1, rate=100, customer=CUSTOMER, cost_center=None, shot=None):
    g.goto("/app/sales-order/new")
    g.set_link("customer", customer)
    fill_items(g, item, qty, rate, "delivery_date")
    if cost_center:
        set_cost_center(g, cost_center, shot)


def new_po(g: Guide, item="Pen", qty=1, rate=100, supplier=SUPPLIER, cost_center=None, shot=None):
    g.goto("/app/purchase-order/new")
    g.set_link("supplier", supplier)
    fill_items(g, item, qty, rate, "schedule_date")
    if cost_center:
        set_cost_center(g, cost_center, shot)


def tax_row(g: Guide, idx: int, charge_type: str, account: str, rate: float | None = None,
            amount: float | None = None):
    if row_count(g, "taxes") < idx:
        add_row(g, "taxes")
    grid_select(g, "taxes", idx, "charge_type", charge_type)
    g.set_grid("taxes", idx, "account_head", account, link=True)
    if rate is not None:
        g.set_grid("taxes", idx, "rate", rate)
    if amount is not None:
        g.set_grid("taxes", idx, "tax_amount", amount)
    g.page.keyboard.press("Escape")
    g.settle()


def rows_cost_center(g: Guide, cost_center: str):
    """Make every item row use `cost_center` (rows decide where income and cost of goods sold post)."""
    rows = g.js("() => cur_frm.doc.items.map(r => r.cost_center)")
    if any(r != f"{cost_center} - IE" for r in rows):
        print(f"   {g.js('() => cur_frm.doctype')} rows were {rows}; setting {cost_center}")
        g.js("""(cc) => Promise.all(cur_frm.doc.items.map(r => frappe.model.set_value(r.doctype, r.name, 'cost_center', cc)))""",
             f"{cost_center} - IE")
        g.settle()


def finish_sale(g: Guide, so: str, pay: bool = True, deliver: bool = True, cost_center: str | None = None):
    """Sales Invoice (+ payment) and Delivery Note for a submitted Sales Order, no screenshots."""
    g.goto(f"/app/sales-order/{so}")
    create_from(g, "Sales Invoice")
    if cost_center:
        rows_cost_center(g, cost_center)
    g.save(); g.submit()
    if pay:
        create_from(g, "Payment")
        g.set_link("mode_of_payment", "Cash")
        g.save(); g.submit()
    if deliver:
        g.goto(f"/app/sales-order/{so}")
        create_from(g, "Delivery Note")
        if cost_center:
            rows_cost_center(g, cost_center)
        g.save(); g.submit()


def gl_for_account(g: Guide, account: str):
    g.goto("/app/query-report/General Ledger")
    g.settle(2000)
    g.js("(a) => frappe.query_report.set_filter_value('account', [a])", account)
    g.settle(2500)
    g.page.locator(".dt-row:visible").first.wait_for()


def tree_node(g: Guide, label: str):
    return g.page.locator(".tree-link:visible").filter(
        has=g.page.locator(".tree-label", has_text=re.compile(rf"^\s*{re.escape(label)}\b"))).first


def tree_add_child(g: Guide, route: str, path: list[str], name_field: str, name: str,
                   select: dict | None = None, shot: str | None = None, title: str = "", caption: str = ""):
    """Open a tree view, expand `path`, select its last node, ⋯ → Add Child, fill and create."""
    g.goto(route)
    g.settle(1500)
    for label in path:
        tree_node(g, label).click()
        g.settle(600)
    more = g.page.locator(".tree-link.selected:visible .tree-more-btn").first
    more.click()
    g.page.wait_for_timeout(500)
    g.group_item("Add Child").click()
    g.settle(800)
    g.set_value(name_field, name)
    for f, v in (select or {}).items():
        g.set_select(f, v)
    if shot:
        g.shot(shot, [Mark(g.field(name_field), "1")] + [Mark(g.field(f), str(i)) for i, f in enumerate(select or {}, 2)],
               crop=g.page.locator(".modal.show .modal-content").last, title=title, caption=caption)
    g.button("Create New").click()
    g.settle(1500)


# ── sections ─────────────────────────────────────────────────────────────────
def s1_vat_sales(g: Guide):
    g.page.set_viewport_size({"width": 1440, "height": 1100})
    try:
        g.goto("/app/account/view/tree")
        g.settle(1500)
        for label in ["Source of Funds", "Current Liabilities", "Duties and Taxes"]:
            tree_node(g, label).click()
            g.settle(600)
        g.shot("coa-vat", [Mark(tree_node(g, "Duties and Taxes"), "1"), Mark(tree_node(g, "VAT"), "2")],
               crop=[g.page.locator(".page-head:visible").first, g.page.locator(".tree:visible").first], scroll=False,
               title="The VAT account",
               caption="VAT collected from customers is owed to the government, so \\badge{2} \\textbf{VAT} sits under "
                       "\\badge{1} \\textbf{Duties and Taxes} in the liabilities.")
    finally:
        g.page.set_viewport_size({"width": 1440, "height": 900})

    new_so(g)
    tax_row(g, 1, "On Net Total", "VAT", rate=7)
    g.field("taxes").scroll_into_view_if_needed()
    row = g.field("taxes").locator('.grid-row[data-idx="1"]').first
    g.shot("so-vat-row", [Mark(g.grid_cell("taxes", 1, "charge_type"), "1"),
                          Mark(g.grid_cell("taxes", 1, "account_head"), "2"),
                          Mark(g.grid_cell("taxes", 1, "rate"), "3")],
           title="Adding VAT by hand",
           caption="In \\textbf{Sales Taxes and Charges} add a row: \\badge{1} Type \\textbf{On Net Total}, "
                   "\\badge{2} Account Head \\textbf{VAT}, \\badge{3} Rate 7.")
    g.field("grand_total").scroll_into_view_if_needed()
    g.shot("so-vat-total", [Mark(g.field("total_taxes_and_charges"), "1"), Mark(g.field("grand_total"), "2")],
           title="Totals with VAT",
           caption="The VAT (7) is added on top: the customer pays a grand total of 107.")
    g.save(); g.submit()
    so = g.docname()
    create_from(g, "Sales Invoice")
    g.save(); g.submit()
    view_ledger(g, "Accounting Ledger", "si-vat-gl", rows=["Debtors", "Sales", "VAT"],
                title="Sales Invoice with VAT: ledger",
                caption="\\textbf{Debtors} 107 is split into \\textbf{Sales} 100 (our income) and \\textbf{VAT} 7, "
                        "which we owe to the government.")
    create_from(g, "Payment")
    g.set_link("mode_of_payment", "Cash")
    g.save(); g.submit()
    g.goto(f"/app/sales-order/{so}")
    create_from(g, "Delivery Note")
    g.save(); g.submit()


def s2_vat_included(g: Guide):
    new_so(g)
    tax_row(g, 1, "On Net Total", "VAT", rate=7)
    g.field("taxes").locator('.grid-row[data-idx="1"] .btn-open-row').first.click()
    g.page.wait_for_timeout(1000)  # the row editor keeps the 'idle' check from settling
    chk = g.page.locator('.frappe-control[data-fieldname="included_in_print_rate"]:visible').first
    chk.locator("input[type=checkbox]").first.check()
    g.page.wait_for_timeout(1500)
    g.shot("vat-included-check", [Mark(chk, "1")], title="Price includes VAT",
           caption="Open the tax row (pencil icon) and tick \\textbf{Is this Tax included in Basic Rate?}: "
                   "the item price of 100 now already contains the VAT.")
    g.page.keyboard.press("Escape")
    g.settle()
    g.field("grand_total").scroll_into_view_if_needed()
    g.field("taxes").scroll_into_view_if_needed()
    g.shot("vat-included-totals", [Mark(g.grid_cell("taxes", 1, "tax_amount"), "1"),
                                   Mark(g.grid_cell("taxes", 1, "total"), "2")],
           title="Totals with VAT included",
           caption="The VAT row now shows \\badge{1} 6.54 of VAT inside the price, and \\badge{2} the total stays "
                   "100 (93.46 net + 6.54 VAT).")
    # Not saved: this order only shows the calculation.


def s3_tax_template(g: Guide):
    g.goto("/app/sales-taxes-and-charges-template")
    g.settle(1200)
    row = g.page.locator(".list-row-container:visible, .list-row:visible").filter(has_text=TAX).first
    g.shot("tax-template-list", [Mark(row, "1")], crop="main", title="Sales tax templates",
           caption="Search for \\textbf{Sales Taxes and Charges Template}. The setup wizard created "
                   "\\textbf{Thailand Tax} for us.")
    row.click()
    g.settle(1500)
    g.field("taxes").scroll_into_view_if_needed()
    g.shot("tax-template", [Mark(g.field("taxes"), "1")], title="The Thailand Tax template",
           caption="The template holds the same row we typed by hand: VAT 7\\% on net total.")

    new_so(g)
    g.set_link("taxes_and_charges", TAX)
    g.settle(1000)
    g.field("taxes_and_charges").scroll_into_view_if_needed()
    g.shot("so-template", [Mark(g.field("taxes_and_charges"), "1"), Mark(g.field("taxes"), "2")],
           title="Using the template",
           caption="On a new order, pick \\badge{1} \\textbf{Sales Taxes and Charges Template}: \\badge{2} the tax "
                   "rows are filled in for you.")
    g.save(); g.submit()
    finish_sale(g, g.docname())


def s4_vat_purchase(g: Guide):
    new_po(g)
    g.set_link("taxes_and_charges", TAX)
    g.settle(1000)
    g.field("taxes_and_charges").scroll_into_view_if_needed()
    g.shot("po-template", [Mark(g.field("taxes_and_charges"), "1"), Mark(g.field("taxes"), "2")],
           title="VAT on a purchase",
           caption="Buying works the same way: pick the \\textbf{Purchase Taxes and Charges Template}. "
                   "We pay 107 for a 100 pen.")
    g.save(); g.submit()
    po = g.docname()
    create_from(g, "Purchase Invoice")
    g.save(); g.submit()
    view_ledger(g, "Accounting Ledger", "pi-vat-gl", rows=["VAT", "Stock Received But", "Creditors"],
                title="Purchase Invoice with VAT: ledger",
                caption="On a purchase the \\textbf{VAT} is a \\emph{debit}: the government owes it back to us "
                        "(it offsets the VAT we collected on sales).")
    create_from(g, "Payment")
    g.set_link("mode_of_payment", "Cash")
    g.save(); g.submit()
    g.goto(f"/app/purchase-order/{po}")
    create_from(g, "Purchase Receipt")
    g.save(); g.submit()

    gl_for_account(g, "VAT - IE")
    acc = g.page.locator('.page-form [data-fieldname="account"]:visible').first
    g.shot("gl-vat", [Mark(acc, "1")], crop=g.report_area(), scroll=False,
           title="General Ledger filtered by VAT",
           caption="The General Ledger filtered by \\badge{1} the \\textbf{VAT} account: credits from sales, a debit "
                   "from the purchase. The balance is what we owe the government this period.")


def s5_withholding(g: Guide):
    tree_add_child(g, "/app/account/view/tree", ["Source of Funds", "Current Liabilities", "Duties and Taxes"],
                   "account_name", WHT_ACCOUNT, select={"account_type": "Tax"}, shot="wht-account",
                   title="New account: WHT Payable",
                   caption="Under \\textbf{Duties and Taxes} add the account \\texttt{WHT Payable} with "
                           "\\badge{2} Account Type \\textbf{Tax}.")
    tree_add_child(g, "/app/account/view/tree", ["Expenses", "Indirect Expenses"],
                   "account_name", "Cleaning Expense")

    # Non-stock service item with its own expense account.
    g.goto("/app/item/new")
    g.set_value("item_code", SERVICE_ITEM)
    g.set_link("item_group", "Services")
    g.set_check("is_stock_item", False)
    g.shot("item-service", [Mark(g.field("item_code"), "1"), Mark(g.field("item_group"), "2"),
                            Mark(g.field("is_stock_item"), "3")],
           title="A non-stock item",
           caption="A service is an item too, but \\badge{3} \\textbf{Maintain Stock} is unticked: it never "
                   "enters a warehouse.")
    g.save()
    g.open_tab("Accounting")
    if not row_count(g, "item_defaults"):
        add_row(g, "item_defaults")
    g.js("""() => { const r = cur_frm.doc.item_defaults[0];
        return frappe.model.set_value(r.doctype, r.name, 'expense_account', 'Cleaning Expense - IE'); }""")
    g.page.wait_for_timeout(800)
    g.field("item_defaults").locator('.grid-row[data-idx="1"] .btn-open-row').first.click()
    g.page.wait_for_timeout(1200)
    exp = g.page.locator('.frappe-control[data-fieldname="expense_account"]:visible').first
    g.shot("item-service-expense", [Mark(exp, "1")], crop="main",
           title="Expense account of the service",
           caption="On the \\textbf{Accounting} tab set the \\textbf{Default Expense Account} to "
                   "\\texttt{Cleaning Expense}, so the cost lands in the right account.")
    g.page.keyboard.press("Escape")
    g.page.wait_for_timeout(800)
    g.save()

    # Tax Withholding Category.
    g.goto("/app/tax-withholding-category/new")
    if g.field("__newname").count():
        g.set_value("__newname", WHT_CATEGORY)
    g.set_value("category_name", WHT_CATEGORY)
    g.set_grid("rates", 1, "from_date", "01-10-2026")
    g.set_grid("rates", 1, "to_date", "30-09-2027")
    g.set_grid("rates", 1, "tax_withholding_rate", 3)
    g.page.keyboard.press("Escape")
    drop_empty_rows(g, "rates", "tax_withholding_rate")
    g.set_grid("accounts", 1, "company", "IE CMU", link=True)
    g.set_grid("accounts", 1, "account", WHT_ACCOUNT, link=True)
    g.page.keyboard.press("Escape")
    drop_empty_rows(g, "accounts", "account")
    g.top()
    g.shot("wht-category", [Mark(g.field("category_name"), "1"), Mark(g.field("rates"), "2"),
                            Mark(g.field("accounts"), "3")],
           title="Tax Withholding Category",
           caption="Search for \\textbf{Tax Withholding Category}: \\badge{1} a name, \\badge{2} the rate (3\\%) and "
                   "the dates it applies, \\badge{3} the account the withheld tax goes to.")
    g.save()

    # Supplier with the category.
    g.goto("/app/supplier/new")
    g.set_value("supplier_name", SERVICE_SUPPLIER)
    g.save()
    g.open_tab("Tax")
    g.set_link("tax_withholding_category", WHT_CATEGORY)
    g.shot("supplier-wht", [Mark(g.tab("Tax"), "1"), Mark(g.field("tax_withholding_category"), "2")],
           title="Supplier with withholding",
           caption="On the supplier's \\textbf{Tax} tab choose the \\textbf{Tax Withholding Category}. "
                   "Every invoice from this supplier now withholds 3\\%.")
    g.save()

    new_po(g, SERVICE_ITEM, 1, 5000, supplier=SERVICE_SUPPLIER)
    g.save(); g.submit()
    create_from(g, "Purchase Invoice")
    g.set_check("apply_tds", True)
    g.settle(1500)
    g.top()
    g.shot("pi-wht", [Mark(g.field("apply_tds"), "1")], title="Consider for Tax Withholding",
           caption="On the Purchase Invoice, \\textbf{Consider for Tax Withholding} is ticked because the supplier "
                   "has a withholding category.")
    g.save()
    g.field("taxes").scroll_into_view_if_needed()
    g.shot("pi-wht-taxes", [Mark(g.field("taxes"), "1")], title="Withholding in the taxes table",
           caption="After saving, the withholding appears as a deduction of 150 (3\\% of 5,000).")
    g.field("outstanding_amount").scroll_into_view_if_needed() if g.field("outstanding_amount").count() else None
    g.submit()
    view_ledger(g, "Accounting Ledger", "pi-wht-gl", rows=["Cleaning Expense", "Creditors", "WHT Payable"],
                title="Purchase Invoice with withholding: ledger",
                caption="The full 5,000 is our expense; we owe the supplier only 4,850 and the government 150.")
    create_from(g, "Payment")
    g.set_link("mode_of_payment", "Cash")
    g.field("paid_amount").scroll_into_view_if_needed()
    g.shot("pe-wht", [Mark(g.field("paid_amount"), "1")], title="Paying the supplier",
           caption="We pay the supplier 4,850.")
    g.save(); g.submit()

    gl_for_account(g, "WHT Payable - IE")
    g.shot("gl-wht", [], crop=g.report_area(), scroll=False, title="General Ledger filtered by WHT Payable",
           caption="The 150 we withheld is owed to the Revenue Department until we file and pay it.")


def s6_shipping(g: Guide):
    new_so(g)
    g.set_link("taxes_and_charges", TAX)
    g.settle(1000)
    tax_row(g, 2, "Actual", "Service", amount=50)
    g.field("taxes").scroll_into_view_if_needed()
    g.shot("so-shipping-row", [Mark(g.field("taxes").locator('.grid-row[data-idx="2"]').first, "1", pad=-1)],
           title="A shipping charge",
           caption="Add a second row: Type \\textbf{Actual} (a fixed amount), Account Head \\textbf{Service} "
                   "(income), Amount 50.")
    g.save(); g.submit()
    so = g.docname()
    create_from(g, "Sales Invoice")
    g.save(); g.submit()
    view_ledger(g, "Accounting Ledger", "si-shipping-gl", rows=["Service"],
                title="Shipping in the ledger",
                caption="The 50 shipping charge is credited to \\textbf{Service}: it is income for us.")
    create_from(g, "Payment")
    g.set_link("mode_of_payment", "Cash")
    g.save(); g.submit()
    g.goto(f"/app/sales-order/{so}")
    create_from(g, "Delivery Note")
    g.save(); g.submit()

    g.goto("/app/shipping-rule/new")
    g.set_value("label", "Flat Rate")
    g.set_select("shipping_rule_type", "Selling")
    g.set_select("calculate_based_on", "Fixed")
    g.set_value("shipping_amount", 50)
    g.set_link("account", "Service")
    if g.field("cost_center").count():
        g.set_link("cost_center", "Main")
    g.shot("shipping-rule", [Mark(g.field("label"), "1"), Mark(g.field("shipping_rule_type"), "2"),
                             Mark(g.field("calculate_based_on"), "3"), Mark(g.field("shipping_amount"), "4"),
                             Mark(g.field("account"), "5")],
           title="Shipping Rule",
           caption="Search for \\textbf{Shipping Rule}: a selling rule with a fixed amount of 50, credited to "
                   "\\textbf{Service}.")
    g.save()

    new_so(g)
    g.set_link("shipping_rule", "Flat Rate")
    g.settle(1500)
    g.field("taxes").scroll_into_view_if_needed()
    g.shot("so-shipping-rule", [Mark(g.field("shipping_rule"), "1"), Mark(g.field("taxes"), "2")],
           title="Using the shipping rule",
           caption="Choose the \\badge{1} \\textbf{Shipping Rule} on an order and the charge is \\badge{2} added "
                   "for you.")
    # Not saved: this order only shows the rule.


def s7_pos(g: Guide):
    # Master data: walk-in customer and a selling price for pencils.
    g.goto("/app/customer/new")
    g.set_value("customer_name", WALK_IN)
    g.set_select("customer_type", "Individual")
    g.save()
    for item, price in (("Pencil", 8), ("Pen", 20)):
        if not api_get(g, "Item Price", [["item_code", "=", item], ["price_list", "=", "Standard Selling"]]):
            g.goto("/app/item-price/new")
            g.set_link("item_code", item)
            g.set_link("price_list", "Standard Selling")
            g.set_value("price_list_rate", price)
            g.page.keyboard.press("Escape")
            g.page.wait_for_timeout(300)
            if item == "Pencil":
                g.shot("item-price", [Mark(g.field("item_code"), "1"), Mark(g.field("price_list"), "2"),
                                      Mark(g.field("price_list_rate"), "3")],
                       title="Item Price",
                       caption="The till looks prices up in a price list. Pencils have never been sold, so search "
                               "for \\textbf{Item Price} and give them a selling price.")
            g.save()

    g.goto("/app/pos-profile/new")
    g.set_value("__newname", POS_PROFILE)
    g.set_link("warehouse", "Stores")
    g.set_link("customer", WALK_IN)
    g.top()
    g.shot("pos-profile", [Mark(g.field("__newname"), "1"), Mark(g.field("warehouse"), "2"),
                           Mark(g.field("customer"), "3")],
           title="POS Profile",
           caption="Search for \\textbf{POS Profile}: \\badge{1} a name for the till, \\badge{2} the warehouse it "
                   "sells from and \\badge{3} the default customer.")
    show_field(g, "payments")
    if not row_count(g, "payments"):
        add_row(g, "payments")
    g.set_grid("payments", 1, "mode_of_payment", "Cash", link=True)
    g.page.keyboard.press("Escape")
    drop_empty_rows(g, "payments", "mode_of_payment")
    g.js("() => { const r = cur_frm.doc.payments[0]; return frappe.model.set_value(r.doctype, r.name, 'default', 1); }")
    g.settle()
    g.field("payments").scroll_into_view_if_needed()
    g.shot("pos-profile-config", [Mark(g.field("payments"), "1")],
           title="POS payment methods",
           caption="The payment methods the till accepts, with \\textbf{Cash} as the default.")
    show_field(g, "applicable_for_users")
    if not row_count(g, "applicable_for_users"):
        add_row(g, "applicable_for_users")
    g.set_grid("applicable_for_users", 1, "user", USER, link=True)
    g.page.keyboard.press("Escape")
    drop_empty_rows(g, "applicable_for_users", "user")
    g.field("applicable_for_users").scroll_into_view_if_needed()
    g.shot("pos-profile-users", [Mark(g.field("applicable_for_users"), "1")],
           title="POS users",
           caption="The users allowed to work at this till. Without this, nobody can open it.")
    show_field(g, "write_off_account")
    g.set_link("write_off_account", "Write Off")
    g.set_link("write_off_cost_center", "Main")
    g.shot("pos-profile-writeoff", [Mark(g.field("write_off_account"), "1"), Mark(g.field("write_off_cost_center"), "2")],
           title="POS write-off account",
           caption="On the \\textbf{Accounting} tab: differences in the cash drawer go to the \\textbf{Write Off} "
                   "account.")
    g.save()

    g.goto("/app/pos-opening-entry/new")
    g.set_link("pos_profile", POS_PROFILE)
    g.settle(1500)
    if g.input("user").input_value() == "":
        g.set_link("user", USER)
    if not row_count(g, "balance_details"):
        g.set_grid("balance_details", 1, "mode_of_payment", "Cash", link=True)
    g.set_grid("balance_details", 1, "opening_amount", 5000)
    g.page.keyboard.press("Escape")
    g.settle()
    g.shot("pos-opening", [Mark(g.field("pos_profile"), "1"), Mark(g.field("user"), "2"),
                           Mark(g.field("balance_details"), "3")],
           title="POS Opening Entry",
           caption="Each morning (or shift) open the till: search for \\textbf{POS Opening Entry}, choose the "
                   "profile and cashier, and \\badge{3} the cash you start with (5,000).")
    g.save(); g.submit()

    g.goto("/app/point-of-sale")
    g.settle(3000)
    g.shot("pos-page", [], crop="full", title="The Point of Sale screen",
           caption="Search for \\textbf{Point of Sale}. Items on the left, the cart on the right.")
    for sale in ([("Pen", 2)], [("Pencil", 3), ("Pen", 1)]):
        for item, n in sale:
            card = g.page.locator(".item-wrapper:visible, .pos-item-wrapper:visible").filter(has_text=item).first
            for _ in range(n):
                card.click()
                g.page.wait_for_timeout(500)
        if sale[0][0] == "Pencil":
            g.shot("pos-cart", [Mark(g.page.locator(".customer-cart-container:visible, .cart-container:visible").first, "1")],
                   crop="full", title="A cart",
                   caption="Click items to add them to the cart. The walk-in customer is selected by default.")
        g.page.locator("button:visible, .checkout-btn:visible").filter(
            has_text=re.compile(r"^\s*Checkout\s*$")).first.click()
        g.settle(1500)
        done = g.page.locator("button:visible, .submit-order-btn:visible").filter(
            has_text=re.compile(r"^\s*Complete Order\s*$")).first
        if sale[0][0] == "Pencil":
            g.shot("pos-payment", [Mark(done, "1")], crop="full", title="Paying at the till",
                   caption="At checkout choose the payment method and click \\textbf{Complete Order}.")
        done.click()
        g.page.wait_for_timeout(1000)
        yes = g.page.locator(".modal.show button:visible").filter(has_text=re.compile(r"^\s*Yes\s*$")).last
        if yes.count():  # "Permanently Submit ...?"
            yes.click()
        g.settle(2500)
        new = g.page.locator("button:visible, .btn:visible").filter(has_text=re.compile(r"^\s*New Order\s*$")).first
        if sale[0][0] == "Pen" and new.count():
            g.shot("pos-receipt", [Mark(new, "1")], crop="full", title="The receipt",
                   caption="After the sale ERPNext shows the receipt: the invoice is \\textbf{Paid}. Print it if "
                           "you like, then \\textbf{New Order} for the next customer.")
        if new.count():
            new.click()
            g.settle(1500)

    # Close the till.
    g.page.locator(".page-head:visible .menu-more-button").first.click()
    g.page.wait_for_timeout(500)
    g.group_item("Close the POS").click()
    g.settle(2500)
    g.page.locator(".modal.show button:visible").filter(has_text=re.compile(r"^\s*Yes\s*$")).last.click() \
        if g.page.locator(".modal.show").count() else None
    g.settle(2500)
    exp = g.js("() => cur_frm.doc.payment_reconciliation[0].expected_amount")
    g.set_grid("payment_reconciliation", 1, "closing_amount", exp - 100)
    g.page.keyboard.press("Escape")
    g.settle()
    g.field("payment_reconciliation").scroll_into_view_if_needed()
    g.shot("pos-closing", [Mark(g.field("payment_reconciliation"), "1")], title="POS Closing Entry",
           caption="At the end of the day close the till: enter the cash you counted. Here it is 100 less than "
                   "expected, and the \\textbf{Difference} column shows the shortfall for the manager to follow up.")
    g.save(); g.submit()

    inv = api_get(g, "Sales Invoice", [["is_pos", "=", 1]])[0]["name"]
    g.goto(f"/app/sales-invoice/{inv}")
    g.top()
    g.shot("pos-invoice", [Mark(g.field("is_pos"), "1"), Mark(g.field("update_stock"), "2")] if g.field("update_stock").count()
           else [Mark(g.field("is_pos"), "1")],
           title="The invoice behind a POS sale",
           caption="Each POS sale is an ordinary Sales Invoice with \\textbf{Include Payment (POS)} and "
                   "\\textbf{Update Stock} ticked: one document does the invoice, the payment and the delivery.")
    view_ledger(g, "Accounting Ledger", "pos-invoice-gl", rows=["Cash", "Sales", "Cost of Goods Sold"],
                title="POS invoice: ledger",
                caption="One document, all the postings: cash in, sales income, and the cost of the goods sold.")


def s8_cost_center(g: Guide):
    # v16 hides cost center / project fields until accounting dimensions are switched on.
    g.goto("/app/accounts-settings")
    show_field(g, "enable_accounting_dimensions")
    g.set_check("enable_accounting_dimensions", True)
    g.shot("enable-dimensions", [Mark(g.field("enable_accounting_dimensions"), "1")],
           title="Enable Accounting Dimensions",
           caption="Cost centers and projects are hidden on documents until you switch them on: search for "
                   "\\textbf{Accounts Settings}, tick \\textbf{Enable Accounting Dimensions} and save.")
    g.save()

    tree_add_child(g, "/app/cost-center/view/tree", ["IE CMU"], "cost_center_name", DEPT, shot="cc-new",
                   title="New cost center",
                   caption="Search for \\textbf{Chart of Cost Centers}, select the company group, \\textbf{\\ldots} "
                           "$\\rightarrow$ \\textbf{Add Child}, and name it \\texttt{Department 1}.")
    def cc_shot():
        g.field("cost_center").scroll_into_view_if_needed()
        g.shot("po-cost-center", [Mark(g.field("cost_center"), "1")], title="Tagging a Purchase Order",
               caption="Open \\textbf{Accounting Dimensions} and set the \\textbf{Cost Center}. "
                       "Check the item rows too: they decide where income and costs are posted.")
    new_po(g, "Pen", 10, 100, cost_center=DEPT, shot=cc_shot)
    g.save(); g.submit()
    po = g.docname()
    create_from(g, "Purchase Invoice")
    g.save(); g.submit()
    create_from(g, "Payment")
    g.set_link("mode_of_payment", "Cash")
    g.save(); g.submit()
    g.goto(f"/app/purchase-order/{po}")
    create_from(g, "Purchase Receipt")
    g.save(); g.submit()

    new_so(g, "Pen", 10, 15, cost_center=DEPT)
    g.save(); g.submit()
    finish_sale(g, g.docname(), cost_center=DEPT)

    g.goto("/app/query-report/Profit and Loss Statement")
    g.settle(2500)
    g.js("(c) => frappe.query_report.set_filter_value('cost_center', [c])", f"{DEPT} - IE")
    g.settle(3000)
    cc = g.page.locator('.page-form [data-fieldname="cost_center"]:visible').first
    g.shot("pnl-cost-center", [Mark(cc, "1")], crop="full", title="Profit and Loss for one cost center",
           caption="The \\textbf{Profit and Loss Statement} filtered by \\badge{1} \\texttt{Department 1}: income 150, "
                   "cost of goods sold 100. The pens sold were valued at the \\emph{oldest} stock price (FIFO), "
                   "not at the 100 the department just paid.")


def s9_period_closing(g: Guide):
    g.goto("/app/period-closing-voucher/new")
    g.set_link("fiscal_year", "2026-2027")
    g.settle(1000)
    g.set_link("closing_account_head", "Retained Earnings")
    g.set_value("remarks", "Closing fiscal year 2026-2027")
    g.top()
    g.shot("pcv", [Mark(g.field("fiscal_year"), "1"), Mark(g.field("closing_account_head"), "2")],
           title="Period Closing Voucher",
           caption="At year end a \\textbf{Period Closing Voucher} moves the profit or loss into \\badge{2} an equity "
                   "account such as Retained Earnings. Don't submit it on your class site.")
    # Not saved: submitting would lock the year for every later chapter.


SECTIONS = [s1_vat_sales, s2_vat_included, s3_tax_template, s4_vat_purchase, s5_withholding,
            s6_shipping, s7_pos, s8_cost_center, s9_period_closing]

if __name__ == "__main__":
    run_chapter(TOPIC, "T04b_taxes_pos", START, SECTIONS, sys.argv[1:])

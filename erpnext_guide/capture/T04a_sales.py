"""Chapter 04a — The sales cycle. Captures every screenshot used in
erpnext_latex/T04a_sales/T04a_sales.tex.

    uv run erpnext_guide/capture/T04a_sales.py              # restore START, capture, checkpoint T04a_C01..
    uv run erpnext_guide/capture/T04a_sales.py --from 4     # restore T04a_C03_*, run sections 4..end
    uv run erpnext_guide/capture/T04a_sales.py --no-restore # capture on the current site state, save nothing
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from erpguide import BASE_URL, Guide, Mark, run_chapter, view_ledger  # noqa: E402

TOPIC = "04a"
START = "T03_C08_partial_and_rejected"  # last checkpoint of Chapter 03

CUSTOMER = "Pen Shop"


# ── helpers ──────────────────────────────────────────────────────────────────
def dock_item(g: Guide, title: str):
    return g.page.locator(f'.dock [title="{title}"]:visible, .dock [aria-label="{title}"]:visible').first


def docs(g: Guide, doctype: str, filters: list, order: str = "creation asc") -> list[dict]:
    r = g.ctx.request.get(f"{BASE_URL}/api/resource/{doctype}", params={
        "filters": json.dumps(filters), "order_by": order, "limit_page_length": 50,
        "fields": json.dumps(["name", "docstatus", "grand_total", "outstanding_amount"] if doctype == "Sales Invoice"
                             else ["name", "docstatus"])})
    return r.json()["data"]


def nth_doc(g: Guide, doctype: str, n: int, **filters) -> str:
    """Name of the n-th (1-based, by creation) submitted document matching the filters."""
    flt = [[doctype, k, "=", v] for k, v in filters.items()] + [[doctype, "docstatus", "=", 1]]
    return docs(g, doctype, flt)[n - 1]["name"]


def create_from(g: Guide, label: str, shot: str | None = None, title: str = "", caption: str = ""):
    """Create → <label> on the current submitted document."""
    btn = g.open_group("Create")
    item = g.group_item(label)
    if shot:
        g.shot(shot, [Mark(btn, "1"), Mark(item, "2")], title=title, caption=caption)
    item.click()
    g.settle(1500)


def search_open(g: Guide, text: str, option: str, shot: str | None = None, title: str = "", caption: str = ""):
    g.page.keyboard.press("Control+k")
    g.page.wait_for_timeout(600)
    g.page.keyboard.type(text, delay=30)
    g.page.wait_for_timeout(1200)
    hit = g.page.locator(".modal.show [role=option]:visible, .modal.show li:visible").filter(
        has_text=re.compile(rf"^\s*{re.escape(option)}\s*$")).first
    if shot:
        g.shot(shot, [Mark(g.page.locator(".modal.show .awesomebar-input-row").first, "1"), Mark(hit, "2")],
               crop="full", title=title, caption=caption)
    hit.click()
    g.settle(2000)


def item_row(g: Guide, table: str = "items", idx: int = 1):
    return g.field(table).locator(f'.grid-row[data-idx="{idx}"]').first


def drop_empty_rows(g: Guide, table: str = "items"):
    """Tabbing out of the last cell adds an empty row; remove it before saving."""
    g.js(f"""() => {{ const t = '{table}';
        cur_frm.doc[t] = (cur_frm.doc[t] || []).filter(r => r.item_code);
        cur_frm.doc[t].forEach((r, i) => r.idx = i + 1);
        cur_frm.refresh_field(t); }}""")
    g.settle()


def new_sales_order(g: Guide, item: str, qty: float, rate: float):
    g.goto("/app/sales-order/new")
    g.set_link("customer", CUSTOMER)
    today = g.js("() => frappe.datetime.str_to_user(frappe.datetime.get_today())")
    g.set_value("delivery_date", today)
    g.page.keyboard.press("Escape")
    g.set_grid("items", 1, "item_code", item, link=True)
    g.set_grid("items", 1, "qty", qty)
    g.set_grid("items", 1, "rate", rate)
    g.page.keyboard.press("Escape")
    drop_empty_rows(g)


# ── sections ─────────────────────────────────────────────────────────────────
def s1_stock(g: Guide):
    g.goto("/desk/selling")
    search_open(g, "Stock Summary", "Open Stock Summary", shot="stock-summary-search",
                title="Searching for Stock Summary",
                caption="Before selling, check what is in the warehouse: search for \\textbf{Stock Summary}.")
    g.shot("stock-summary", [], crop="full", title="Stock Summary",
           caption="Stock Summary: 500 pens and 950 pencils in \\textbf{Stores}, plus the 50 rejected pencils "
                   "from Chapter 3 in their own warehouse.")

    g.goto("/app/query-report/Stock Balance")
    g.settle(2500)
    gen = g.page.locator(".page-head:visible button").filter(
        has_text=re.compile(r"^\s*Generate New Report\s*$")).first
    if not g.page.locator(".dt-row:visible").count() and gen.count():
        g.shot("stock-balance-generate", [Mark(gen, "1")], crop="full",
               title="Stock Balance: a background report",
               caption="Search for \\textbf{Stock Balance}. It is a \\emph{background report}: it can take a "
                       "while on a big system, so ERPNext builds it on request. Click \\textbf{Generate New Report}.")
        gen.click()
        for _ in range(30):  # the background worker usually needs a few seconds
            g.page.wait_for_timeout(2000)
            if g.page.locator(".dt-row:visible").count():
                break
            g.page.reload()
            g.settle(1500)
    g.page.locator(".dt-row:visible").first.wait_for()
    val = g.page.locator(".dt-row-header .dt-cell:visible").filter(has_text=re.compile(r"^\s*Valuation Rate\s*$")).first
    if val.count():
        val.scroll_into_view_if_needed()
    marks = [Mark(g.report_row("Pen", "Item"), "1", pad=-2)]
    if val.count():
        marks.append(Mark(val, "2"))
    g.shot("stock-balance", marks, crop=g.report_area(), scroll=False,
           within=g.page.locator(".dt-scrollable:visible").first,
           title="Stock Balance: valuation rate",
           caption="The \\textbf{Stock Balance} report shows each item per warehouse with its \\badge{2} "
                   "\\textbf{Valuation Rate}, the average cost. A pen cost us 10, so we sell above that.")


def s2_sales_order(g: Guide):
    g.goto("/desk/selling")
    item = g.sidebar("Sales Order")
    g.shot("selling-sidebar", [Mark(dock_item(g, "Selling"), "1"), Mark(item, "2")], crop="full",
           title="Opening Sales Order",
           caption="\\textbf{Selling} in the dock $\\rightarrow$ \\textbf{Sales Order}.")
    item.click()
    g.settle(1200)
    g.primary().click()
    g.settle(1200)

    inp = g.input("customer")
    g.type_link(inp, CUSTOMER)
    create = g.dropdown_option("Create a new Customer")
    g.shot("so-create-customer", [Mark(g.field("customer"), "1"), Mark(create, "2")],
           title="New customer from the Customer field",
           caption="The customer doesn't exist yet. Type the name and pick \\textbf{Create a new Customer}.")
    create.click()
    g.settle(1000)
    g.set_value("customer_name", CUSTOMER)
    if g.field("customer_type").count():
        g.set_select("customer_type", "Company")
    g.shot("customer-quick-entry", [Mark(g.field("customer_name"), "1"), Mark(g.field("customer_type"), "2"),
                                    Mark(g.button("Save"), "3")],
           crop=g.page.locator(".modal.show .modal-content").last,
           title="New customer",
           caption="Quick entry for the customer: a name and the customer type are enough.")
    g.button("Save").click()
    g.settle(1500)

    today = g.js("() => frappe.datetime.str_to_user(frappe.datetime.get_today())")
    g.set_value("delivery_date", today)
    g.page.keyboard.press("Escape")
    g.set_grid("items", 1, "item_code", "Pen", link=True)
    g.set_grid("items", 1, "qty", 100)
    g.set_grid("items", 1, "rate", 20)
    g.page.keyboard.press("Escape")
    drop_empty_rows(g)
    g.top()
    g.shot("so-header", [Mark(g.field("customer"), "1"), Mark(g.field("delivery_date"), "2")],
           title="Sales Order: customer and delivery date",
           caption="The customer and the date we promise to deliver.")
    g.field("items").scroll_into_view_if_needed()
    g.shot("so-items", [Mark(g.grid_cell("items", 1, "qty"), "1"), Mark(g.grid_cell("items", 1, "rate"), "2"),
                        Mark(g.grid_cell("items", 1, "amount"), "3")],
           title="Sales Order items",
           caption="100 pens at 20 each: the amount is 2,000.")
    g.save()
    g.submit()
    g.top()
    g.shot("so-submitted", [Mark(g.status(), "1")], title="Sales Order submitted",
           caption="The submitted Sales Order is \\textbf{To Deliver and Bill}. It changes no ledger yet.")


def s3_sales_invoice(g: Guide):
    so = nth_doc(g, "Sales Order", 1, customer=CUSTOMER)
    g.goto(f"/app/sales-order/{so}")
    create_from(g, "Sales Invoice", shot="so-create-si", title="Creating the Sales Invoice",
                caption="From the Sales Order choose \\textbf{Create} $\\rightarrow$ \\textbf{Sales Invoice}.")
    g.top()
    g.shot("si-filled", [Mark(g.field("customer"), "1"), Mark(g.grid("items"), "2")],
           title="Sales Invoice filled in",
           caption="Customer and items are copied from the order.")
    g.save()
    g.submit()
    g.top()
    g.shot("si-submitted", [Mark(g.status(), "1")], title="Sales Invoice submitted",
           caption="The submitted invoice is \\textbf{Unpaid}: the customer owes us 2,000.")
    view_ledger(g, "Accounting Ledger", "si-gl", rows=["Debtors", "Sales"],
                title="Sales Invoice: ledger entries",
                caption="Ledger entries of the Sales Invoice: \\textbf{Debtors} is debited, \\textbf{Sales} is credited.")


def s4_payment(g: Guide):
    si = nth_doc(g, "Sales Invoice", 1, customer=CUSTOMER)
    g.goto(f"/app/sales-invoice/{si}")
    create_from(g, "Payment", shot="si-create-payment", title="Receiving the payment",
                caption="From the Sales Invoice choose \\textbf{Create} $\\rightarrow$ \\textbf{Payment}.")
    g.set_link("mode_of_payment", "Cash")
    g.top()
    g.shot("pe-receive", [Mark(g.field("payment_type"), "1"), Mark(g.field("mode_of_payment"), "2"),
                          Mark(g.field("party"), "3")],
           title="Payment Entry: Receive",
           caption="This time the \\textbf{Payment Type} is \\textbf{Receive}: money comes in. Choose Cash.")
    g.field("paid_amount").scroll_into_view_if_needed()
    g.shot("pe-receive-amount", [Mark(g.field("paid_amount"), "1")], title="Payment Entry: amount",
           caption="The amount comes from the invoice.")
    g.save()
    g.submit()
    view_ledger(g, "Ledger", "pe-receive-gl", rows=["Cash", "Debtors"],
                title="Payment Entry: ledger entries",
                caption="Ledger of the payment: \\textbf{Cash} is debited, \\textbf{Debtors} is credited.")


def s5_delivery_note(g: Guide):
    so = nth_doc(g, "Sales Order", 1, customer=CUSTOMER)
    g.goto(f"/app/sales-order/{so}")
    create_from(g, "Delivery Note", shot="so-create-dn", title="Creating the Delivery Note",
                caption="Back on the Sales Order: \\textbf{Create} $\\rightarrow$ \\textbf{Delivery Note}.")
    g.field("items").scroll_into_view_if_needed()
    g.shot("dn-items", [Mark(g.grid_cell("items", 1, "qty"), "1"), Mark(g.grid_cell("items", 1, "warehouse"), "2")],
           title="Delivery Note items",
           caption="Check the quantity and the warehouse the goods leave from.")
    g.save()
    g.submit()
    g.top()
    g.shot("dn-submitted", [Mark(g.status(), "1")], title="Delivery Note submitted",
           caption="The submitted Delivery Note.")
    view_ledger(g, "Stock Ledger", "dn-sle", rows=[], title="Delivery Note: stock ledger",
                caption="Stock Ledger: 100 pens left the Stores warehouse, valued at 10 each.")
    view_ledger(g, "Accounting Ledger", "dn-gl", rows=["Cost of Goods Sold", "Stock In Hand"],
                title="Delivery Note: ledger entries",
                caption="Accounting ledger of the delivery: \\textbf{Cost of Goods Sold} is debited, "
                        "\\textbf{Stock In Hand} is credited by 1,000.")
    so_status = g.js("() => 0")
    g.goto(f"/app/sales-order/{so}")
    g.top()
    g.shot("so-completed", [Mark(g.status(), "1")], title="Sales Order completed",
           caption="Billed, paid and delivered: the Sales Order is \\textbf{Completed}.")


def s6_partial(g: Guide):
    new_sales_order(g, "Pen", 50, 20)
    g.save()
    g.submit()
    so = g.docname()

    # Change the quantity on the submitted order.
    g.top()
    upd = g.page.locator(".page-head:visible button").filter(has_text=re.compile(r"^\s*Update Items\s*$")).first
    g.shot("so2-update-items-btn", [Mark(upd, "1")], title="Update Items",
           caption="A submitted Sales Order can still be changed with \\textbf{Update Items} --- as long as "
                   "nothing has been billed or delivered.")
    upd.click()
    g.settle(1000)
    dlg = g.page.locator(".modal.show .modal-content").last
    qty = dlg.locator('.grid-row[data-idx="1"] [data-fieldname="qty"]').first
    qty.click()
    qi = qty.locator("input:visible").first
    qi.fill("55")
    qi.press("Tab")
    g.settle()
    g.shot("so2-update-items", [Mark(qty, "1"), Mark(g.button("Update"), "2")], crop=dlg,
           title="Changing the quantity",
           caption="Change the quantity to 55 and click \\textbf{Update}. No cancel and amend needed.")
    g.button("Update").click()
    g.settle(2000)

    # First invoice: only 30.
    create_from(g, "Sales Invoice")
    g.set_grid("items", 1, "qty", 30)
    g.page.keyboard.press("Escape")
    g.field("items").scroll_into_view_if_needed()
    g.shot("si2-partial", [Mark(g.grid_cell("items", 1, "qty"), "1")], title="Invoicing part of the order",
           caption="Bill only 30 of the 55 pens for now.")
    g.save()
    g.submit()

    g.goto(f"/app/sales-order/{so}")
    g.top()
    g.shot("so2-partly-billed", [Mark(g.status(), "1")], title="Sales Order partly billed",
           caption="The order knows that only part of it has been billed.")
    create_from(g, "Sales Invoice")
    g.field("items").scroll_into_view_if_needed()
    g.shot("si3-rest", [Mark(g.grid_cell("items", 1, "qty"), "1")], title="Invoicing the rest",
           caption="A second invoice from the same order is pre-filled with the 25 pens not yet billed.")
    g.save()
    g.submit()

    # Pay the second invoice in two parts.
    create_from(g, "Payment")
    g.set_link("mode_of_payment", "Cash")
    g.set_value("paid_amount", 400)
    g.field("paid_amount").scroll_into_view_if_needed()
    g.shot("pe-partial", [Mark(g.field("paid_amount"), "1")], title="Paying part of an invoice",
           caption="The customer pays only 400 of the 500 now. Change \\textbf{Paid Amount}.")
    g.save()
    g.submit()
    si3 = nth_doc(g, "Sales Invoice", 3, customer=CUSTOMER)
    g.goto(f"/app/sales-invoice/{si3}")
    g.top()
    g.shot("si3-partly-paid", [Mark(g.status(), "1")], title="Invoice partly paid",
           caption="The invoice is \\textbf{Partly Paid}.")
    create_from(g, "Payment")
    g.set_link("mode_of_payment", "Cash")
    g.field("paid_amount").scroll_into_view_if_needed()
    g.shot("pe-rest", [Mark(g.field("paid_amount"), "1")], title="Paying the rest",
           caption="The next payment is pre-filled with the 100 still outstanding.")
    g.save()
    g.submit()

    # Deliver only 30.
    g.goto(f"/app/sales-order/{so}")
    create_from(g, "Delivery Note")
    g.set_grid("items", 1, "qty", 30)
    g.page.keyboard.press("Escape")
    g.save()
    g.submit()
    g.goto(f"/app/sales-order/{so}")
    g.top()
    conn = g.tab("Connections")
    g.shot("so2-to-deliver", [Mark(g.status(), "1"), Mark(conn, "2")], title="Partly delivered",
           caption="Fully billed, but only 30 of 55 delivered: the order is still \\textbf{To Deliver}. "
                   "\\badge{2} \\textbf{Connections} lists every document made from this order.")
    g.open_tab("Connections")
    g.shot("so2-connections", [], title="Connections tab",
           caption="Two invoices, one delivery note --- and the payments are linked to the invoices.")


def s7_receivable(g: Guide):
    g.goto("/app/sales-invoice")
    g.settle(1200)
    g.shot("si-list", [], crop="main", title="Sales Invoice list",
           caption="The Sales Invoice list shows each invoice's status: Paid or Unpaid.")
    g.goto("/app/query-report/Accounts Receivable")
    g.settle(2500)
    g.page.locator(".dt-row:visible").first.wait_for()
    g.shot("ar", [Mark(g.report_row(CUSTOMER, "Party"), "1", pad=-2)], crop=g.report_area(), scroll=False,
           within=g.page.locator(".dt-scrollable:visible").first,
           title="Accounts Receivable",
           caption="\\textbf{Accounts Receivable}: the first invoice of the second order (600) is still open, "
                   "with its age in days.")


def s8_return(g: Guide):
    dn = nth_doc(g, "Delivery Note", 1, customer=CUSTOMER, is_return=0)
    g.goto(f"/app/delivery-note/{dn}")
    create_from(g, "Sales Return", shot="dn-create-return", title="Creating a Sales Return",
                caption="The customer brings back 5 pens. On the first Delivery Note: \\textbf{Create} "
                        "$\\rightarrow$ \\textbf{Sales Return}.")
    g.set_grid("items", 1, "qty", -5)
    g.page.keyboard.press("Escape")
    g.top()
    g.field("items").scroll_into_view_if_needed()
    g.shot("dn-return-items", [Mark(g.grid_cell("items", 1, "qty"), "1")], title="Return quantity",
           caption="A Sales Return is a Delivery Note with a \\textbf{negative} quantity. Change it to $-5$.")
    g.save()
    g.submit()
    view_ledger(g, "Stock Ledger", "dn-return-sle", rows=[], title="Sales Return: stock ledger",
                caption="Stock Ledger: 5 pens came back into Stores.")
    view_ledger(g, "Accounting Ledger", "dn-return-gl", rows=["Stock In Hand", "Cost of Goods Sold"],
                title="Sales Return: ledger entries",
                caption="The reverse of a delivery: \\textbf{Stock In Hand} is debited and \\textbf{Cost of Goods "
                        "Sold} credited by 50.")

    # Credit note against the original invoice.
    si = nth_doc(g, "Sales Invoice", 1, customer=CUSTOMER, is_return=0)
    g.goto(f"/app/sales-invoice/{si}")
    create_from(g, "Return / Credit Note", shot="si-create-credit-note", title="Creating a Credit Note",
                caption="The money side: on the original Sales Invoice, \\textbf{Create} $\\rightarrow$ "
                        "\\textbf{Return / Credit Note}.")
    g.set_grid("items", 1, "qty", -5)
    g.page.keyboard.press("Escape")
    g.top()
    g.shot("cn-header", [Mark(g.field("is_return"), "1"), Mark(g.field("return_against"), "2")],
           title="Credit Note",
           caption="A Credit Note is a Sales Invoice with \\textbf{Is Return (Credit Note)} ticked. "
                   "\\badge{2} \\textbf{Return Against} links it to the original invoice.")
    g.field("items").scroll_into_view_if_needed()
    g.shot("cn-items", [Mark(g.grid_cell("items", 1, "qty"), "1")], title="Credit Note quantity",
           caption="Credit for the 5 returned pens ($-5 \\times 20 = -100$).")
    g.save()
    msg = g.page.locator(".modal.show .modal-content:visible").last
    if msg.count():
        g.shot("cn-message", [], crop=msg, title="Update Outstanding for Self",
               caption="ERPNext explains: with \\textbf{Update Outstanding for Self} ticked, the credit note keeps "
                       "its own balance ($-100$) instead of reducing the original invoice, and you can use "
                       "\\textbf{Payment Reconciliation} to apply it later.")
        g.page.keyboard.press("Escape")
        g.settle()
    g.submit()
    if g.page.locator(".modal.show .modal-content:visible").count():  # the same message after submit
        g.page.keyboard.press("Escape")
        g.settle()
    view_ledger(g, "Accounting Ledger", "cn-gl", rows=["Sales", "Debtors"],
                title="Credit Note: ledger entries",
                caption="The credit note reverses part of the sale: \\textbf{Sales} is debited, \\textbf{Debtors} "
                        "credited by 100. Pen Shop now has 100 of credit with us.")

    # Next sale uses the credit.
    new_sales_order(g, "Pen", 10, 20)
    g.save()
    g.submit()
    so = g.docname()
    create_from(g, "Sales Invoice")
    g.save()
    g.submit()
    new_si = g.docname()

    g.goto("/app/payment-reconciliation")
    g.settle(1200)
    g.set_link("party_type", "Customer")
    g.set_link("party", CUSTOMER)
    get = g.page.locator(".page-head:visible button, .form-page button:visible").filter(
        has_text=re.compile(r"^\s*Get Unreconciled Entries\s*$")).first
    g.shot("recon-get", [Mark(g.field("party_type"), "1"), Mark(g.field("party"), "2"), Mark(get, "3")],
           title="Payment Reconciliation",
           caption="Search for \\textbf{Payment Reconciliation}. Choose the customer and click "
                   "\\textbf{Get Unreconciled Entries}.")
    get.click()
    g.settle(2500)
    g.shot("recon-entries", [Mark(g.field("invoices"), "1"), Mark(g.field("payments"), "2")],
           title="Unreconciled entries",
           caption="\\badge{1} Open invoices on one side, \\badge{2} unused credits (our credit note) on the other.")
    # Tick only the new invoice, and the credit note.
    inv_row = g.field("invoices").locator(".grid-row[data-idx]").filter(has_text=new_si).first
    inv_row.locator(".grid-row-check").first.check()
    for row in g.field("payments").locator(".grid-row[data-idx]").all():
        box = row.locator(".grid-row-check").first
        if box.count() and not box.is_checked():
            box.check()
    g.settle()
    g.shot("recon-ticked", [Mark(inv_row, "1", pad=-1), Mark(g.field("payments"), "2")],
           title="Choosing what to match",
           caption="Tick \\badge{1} the new invoice (not the older unpaid one) and \\badge{2} the credit note.")
    alloc = g.page.locator(".page-head:visible button, .form-page button:visible").filter(
        has_text=re.compile(r"^\s*Allocate\s*$")).first
    alloc.click()
    g.settle(2000)
    rec = g.page.locator(".page-head:visible button, .form-page button:visible").filter(
        has_text=re.compile(r"^\s*Reconcile\s*$")).first
    g.field("allocation").scroll_into_view_if_needed()
    g.shot("recon-allocation", [Mark(g.field("allocation"), "1"), Mark(rec, "2")],
           title="Allocating the credit",
           caption="Click \\textbf{Allocate}, check the \\badge{1} allocation (100 of the credit against the "
                   "new invoice) and click \\badge{2} \\textbf{Reconcile}.")
    rec.click()
    g.settle(2500)

    g.goto(f"/app/sales-invoice/{new_si}")
    create_from(g, "Payment")
    g.set_link("mode_of_payment", "Cash")
    g.field("paid_amount").scroll_into_view_if_needed()
    g.shot("pe-after-credit", [Mark(g.field("paid_amount"), "1")], title="Paying the rest after the credit",
           caption="The invoice was 200; after the 100 credit the payment is pre-filled with 100.")
    g.save()
    g.submit()

    g.goto(f"/app/sales-order/{so}")
    create_from(g, "Delivery Note")
    g.save()
    g.submit()

    # The first order is "To Deliver" again after the return; we won't re-deliver, so close it.
    so1 = nth_doc(g, "Sales Order", 1, customer=CUSTOMER)
    g.goto(f"/app/sales-order/{so1}")
    g.top()
    btn = g.open_group("Status")
    close = g.group_item("Close")
    g.shot("so1-close", [Mark(g.status(), "1"), Mark(btn, "2"), Mark(close, "3")], title="Closing an order",
           caption="After the return the first order is \\badge{1} \\textbf{To Deliver} again: 5 pens came back. "
                   "We won't send them again, so \\badge{2} \\textbf{Status} $\\rightarrow$ \\badge{3} \\textbf{Close}.")
    close.click()
    g.settle(1500)
    g.top()
    g.shot("so1-closed", [Mark(g.status(), "1")], title="Order closed",
           caption="The order is \\textbf{Closed}: nothing more is expected from it.")


SECTIONS = [s1_stock, s2_sales_order, s3_sales_invoice, s4_payment, s5_delivery_note,
            s6_partial, s7_receivable, s8_return]

if __name__ == "__main__":
    run_chapter(TOPIC, "T04a_sales", START, SECTIONS, sys.argv[1:])

"""Chapter 03 — Purchase. Captures every screenshot used in
erpnext_latex/T03_purchase/T03_purchase.tex.

    uv run erpnext_guide/capture/T03_purchase.py              # restore START, capture, checkpoint T03_C01..C08
    uv run erpnext_guide/capture/T03_purchase.py --from 5     # restore T03_C04_*, run sections 5..end
    uv run erpnext_guide/capture/T03_purchase.py --no-restore # capture on the current site state, save nothing
    GUIDE_STYLE=spot uv run erpnext_guide/capture/T03_purchase.py   # dimmed variant → img-spot/ (no checkpoints)
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from erpguide import BASE_URL, Guide, Mark, first_doc, run_chapter, view_ledger  # noqa: E402

TOPIC = 3
START = "T02_C08_cancel_amend_delete"  # last checkpoint of Chapter 02


def s1_supplier(g: Guide):
    g.goto("/app/buying")
    g.shot("buying-workspace", [Mark(g.sidebar("Supplier"), "1")], crop="full",
           title="Buying workspace", caption="The Buying workspace. Suppliers are listed in the sidebar.")

    g.sidebar("Supplier").click()
    g.settle()
    g.shot("supplier-list", [Mark(g.primary(), "1")],
           title="Supplier list", caption="The empty Supplier list. Click \\textbf{Add Supplier}.")

    g.primary().click()
    g.settle()
    g.set_value("supplier_name", "Pen Factory")
    g.shot("supplier-quick-entry",
           [Mark(g.field("supplier_name"), "1"), Mark(g.field("supplier_type"), "2"), Mark(g.button("Save"), "3")],
           crop=g.page.locator(".modal.show .modal-content"),
           title="New supplier", caption="The quick-entry dialog. Only the supplier name and type are required.")
    g.button("Save").click()
    g.settle(1000)

    g.goto("/app/supplier/Pen Factory")
    g.shot("supplier-form", [Mark(g.field("overview_html"), "1"), Mark(g.tab("Connections"), "2")],
           title="Supplier form", caption="The saved supplier. Once you start trading with this supplier, the "
                   "\\textbf{Overview} and \\textbf{Connections} tabs list every related document.")
    g.open_tab("Accounting")
    g.shot("supplier-accounting", [Mark(g.tab("Accounting"), "1"), Mark(g.field("accounts"), "2")],
           title="Supplier accounting tab", caption="The \\textbf{Accounting} tab lets you set a default payable account for this supplier.")


def s2_purchase_order(g: Guide):
    g.goto("/app/buying")
    g.sidebar("Purchase Order").click()
    g.settle()
    g.shot("po-list", [Mark(g.sidebar("Purchase Order"), "1"), Mark(g.primary(), "2")], crop="full",
           title="Purchase Order list", caption="Open \\textbf{Purchase Order} from the Buying sidebar and click \\textbf{Add Purchase Order}.")
    g.primary().click()
    g.settle()

    today = g.js("() => frappe.datetime.str_to_user(frappe.datetime.get_today())")
    g.set_link("supplier", "Pen Factory")
    g.set_value("schedule_date", today)
    g.page.keyboard.press("Escape")
    g.shot("po-header", [Mark(g.field("supplier"), "1"), Mark(g.field("schedule_date"), "2")],
           title="Purchase Order: supplier and date", caption="Choose the supplier and the date you need the goods (\\textbf{Required By}).")

    # Item does not exist yet → create it from the dropdown.
    cell = g.grid_cell("items", 1, "item_code")
    cell.click()
    inp = cell.locator("input:visible").first
    g.type_link(inp, "Pen")
    create = g.dropdown_option("Create a new Item")
    g.shot("po-item-create-new", [Mark(cell, "1"), Mark(create, "2")],
           title="Creating an item from the order", caption="The item \\texttt{Pen} does not exist yet. Pick \\textbf{Create a new Item} straight from the dropdown.")
    create.click()
    g.settle(800)
    g.set_value("item_code", "Pen")
    g.set_link("item_group", "Products")
    g.shot("item-quick-entry",
           [Mark(g.field("item_code"), "1"), Mark(g.field("item_group"), "2"), Mark(g.button("Save"), "3")],
           crop=g.page.locator(".modal.show .modal-content"),
           title="New item", caption="Quick entry for a new item: an item code and an item group are enough.")
    g.button("Save").click()
    g.settle(1200)

    g.set_grid("items", 1, "qty", 500)
    g.set_grid("items", 1, "rate", 10)
    g.page.keyboard.press("Escape")
    g.settle()
    g.shot("po-items",
           [Mark(g.grid_cell("items", 1, "qty"), "1"), Mark(g.grid_cell("items", 1, "rate"), "2"),
            Mark(g.grid_cell("items", 1, "amount"), "3")],
           title="Purchase Order items", caption="Enter the quantity and the agreed rate. The amount is calculated for you.")
    g.shot("po-totals", [Mark(g.field("grand_total"), "1")],
           title="Purchase Order totals", caption="Scroll down to check the totals before saving.")

    g.save()
    g.top()
    g.shot("po-saved-draft", [Mark(g.status(), "1"), Mark(g.primary(), "2")],
           title="Purchase Order draft", caption="After saving, the document is a \\textbf{Draft}. Click \\textbf{Submit} to confirm it.")
    g.submit(confirm_shot="po-submit-confirm", caption="Confirm the submission.")
    g.top()
    g.shot("po-submitted", [Mark(g.status(), "1")],
           title="Purchase Order submitted", caption="The submitted Purchase Order. Its status is now \\textbf{To Receive and Bill}.")
    print("PO:", g.docname())


ASSETS = Path(__file__).resolve().parents[1] / "assets"


def s2b_print(g: Guide):
    po = first_doc(g, "Purchase Order", supplier="Pen Factory")
    g.goto(f"/app/purchase-order/{po}")
    btn = g.page.locator(".form-sidebar:visible button, .form-sidebar:visible a").filter(
        has=g.page.locator("svg use[href*='printer']")).first
    g.shot("po-print-button", [Mark(btn, "1")], title="Print button", caption="The printer icon opens the print view of the Purchase Order.")
    btn.click()
    g.settle(2500)
    # A fresh site asks for company details (for the letterhead) the first time you print.
    title = g.page.locator(".modal.show .modal-title").filter(has_text="Company Details")
    if title.count():
        skip = g.button("Skip")
        g.shot("po-print-company-details", [Mark(skip, "1")], crop=g.page.locator(".modal.show .modal-content").last,
               title="Company details for printing", caption="The first time you print, ERPNext asks for company details for the letterhead. "
                       "You can fill them in now or click \\textbf{Skip}.")
        skip.click()
        g.settle(1500)
    g.shot("po-print-preview", [], crop="full",
           title="Purchase Order print preview", caption="Print preview of the Purchase Order. From here you can print or download a PDF to send to the supplier.")


def s3_purchase_invoice(g: Guide):
    g.goto("/app/buying")
    g.sidebar("Purchase Invoice").click()
    g.settle()
    g.primary().click()
    g.settle()
    btn = g.open_group("Get Items From")
    item = g.group_item("Purchase Order")
    g.shot("pi-get-items-menu", [Mark(btn, "1"), Mark(item, "2")],
           title="Purchase Invoice: Get Items From", caption="On a new Purchase Invoice, use \\textbf{Get Items From} $\\rightarrow$ \\textbf{Purchase Order}.")
    item.click()
    g.settle(1500)
    dialog = g.page.locator(".modal.show .modal-content").last
    row = dialog.locator(".dt-row:visible, .list-item-container:visible, .list-row:visible").filter(has_text="Pen Factory").first
    row.locator("input[type=checkbox]").first.check()
    get = g.button("Get Items")
    g.shot("pi-select-po", [Mark(row, "1"), Mark(get, "2")], crop=dialog,
           title="Selecting the Purchase Order", caption="Tick the Purchase Order and click \\textbf{Get Items}.")
    get.click()
    g.settle(1500)
    g.top()
    g.shot("pi-filled", [Mark(g.field("supplier"), "1"), Mark(g.grid("items"), "2")],
           title="Purchase Invoice filled in", caption="Supplier and items are copied from the Purchase Order.")
    g.save()
    g.submit()
    g.top()
    g.shot("pi-submitted", [Mark(g.status(), "1")],
           title="Purchase Invoice submitted", caption="The submitted Purchase Invoice. You now owe the supplier (status \\textbf{Unpaid}).")

    # Attach the supplier's original invoice.
    att = g.page.locator(".form-sidebar:visible .form-attachments").first
    add = att.locator(".add-attachment-btn").first
    g.shot("pi-attach-button", [Mark(add, "1")], title="Attachments panel", caption="Use \\textbf{Attachments} in the side panel to keep the supplier's original document.")
    add.click()
    g.settle(800)
    g.page.locator(".modal.show input[type=file]").first.set_input_files(str(ASSETS / "supplier-invoice-pen-factory.pdf"))
    g.page.wait_for_timeout(800)
    up = g.button("Upload")
    g.shot("pi-attach-upload", [Mark(up, "1")], crop=g.page.locator(".modal.show .modal-content").last,
           title="Uploading the supplier's invoice", caption="Drop the file into the dialog and click \\textbf{Upload}.")
    up.click()
    g.settle(1500)
    g.shot("pi-attached", [Mark(att, "1")], title="Supplier's invoice attached", caption="The PDF is now attached to the Purchase Invoice.")

    view_ledger(g, "Accounting Ledger", "pi-gl", rows=["Stock Received But", "Creditors"],
                title="Purchase Invoice: ledger entries", caption="Ledger entries of the Purchase Invoice: Stock Received But Not Billed is debited and Creditors is credited.")


def s4_payment(g: Guide):
    pi = first_doc(g, "Purchase Invoice", supplier="Pen Factory")
    g.goto(f"/app/purchase-invoice/{pi}")
    btn = g.open_group("Create")
    item = g.group_item("Payment")
    g.shot("pi-create-payment", [Mark(btn, "1"), Mark(item, "2")],
           title="Creating the payment", caption="From the Purchase Invoice choose \\textbf{Create} $\\rightarrow$ \\textbf{Payment}.")
    item.click()
    g.settle(1500)
    g.set_link("mode_of_payment", "Cash")
    g.top()
    g.shot("pe-mode", [Mark(g.field("mode_of_payment"), "1"), Mark(g.field("party"), "2")],
           title="Payment Entry: mode of payment", caption="The Payment Entry is pre-filled. Choose the \\textbf{Mode of Payment} (Cash).")
    g.field("paid_amount").scroll_into_view_if_needed()
    g.shot("pe-amount", [Mark(g.field("paid_amount"), "1")], title="Payment Entry: amount", caption="The amount to pay is taken from the invoice.")
    g.save()
    g.submit()
    g.top()
    g.shot("pe-submitted", [Mark(g.status(), "1")], title="Payment Entry submitted", caption="The submitted Payment Entry.")
    view_ledger(g, "Ledger", "pe-gl", rows=["Creditors", "Cash"],
                title="Payment Entry: ledger entries", caption="Ledger entries of the payment: Creditors is debited (debt goes down) and Cash is credited.")


def s5_purchase_receipt(g: Guide):
    po = first_doc(g, "Purchase Order", supplier="Pen Factory")
    g.goto(f"/app/purchase-order/{po}")
    btn = g.open_group("Create")
    item = g.group_item("Purchase Receipt")
    g.shot("po-create-pr", [Mark(btn, "1"), Mark(item, "2")],
           title="Creating the Purchase Receipt", caption="Go back to the Purchase Order and choose \\textbf{Create} $\\rightarrow$ \\textbf{Purchase Receipt}.")
    item.click()
    g.settle(1500)
    g.field("items").scroll_into_view_if_needed()
    g.shot("pr-items", [Mark(g.grid_cell("items", 1, "qty"), "1"), Mark(g.grid_cell("items", 1, "warehouse"), "2")],
           title="Purchase Receipt items", caption="Check the accepted quantity and the warehouse the goods go into.")
    g.save()
    g.submit()
    g.top()
    g.shot("pr-submitted", [Mark(g.status(), "1")], title="Purchase Receipt submitted", caption="The submitted Purchase Receipt.")
    view_ledger(g, "Stock Ledger", "pr-sle", rows=[], title="Purchase Receipt: stock ledger", caption="Stock Ledger: 500 pens came into the Stores warehouse.")
    view_ledger(g, "Accounting Ledger", "pr-gl", rows=["Stock In Hand", "Stock Received But"],
                title="Purchase Receipt: ledger entries", caption="Accounting ledger of the receipt: Stock In Hand is debited, Stock Received But Not Billed is credited.")


def s5b_chart_of_accounts(g: Guide):
    g.page.set_viewport_size({"width": 1440, "height": 1500})  # tall page for the tree
    try:
        g.goto("/app/account/view/tree")
        g.settle(1500)
        # Expand the path down to the accounts we care about (clicking toggles a node).
        for label in ["(Assets)", "Current Assets", "Stock Assets", "(Liabilities)",
                      "Current Liabilities", "Accounts Payable", "Stock Liabilities"]:
            g.page.locator(".tree-link:visible").filter(has_text=label).first.click()
            g.settle(600)
        names = ["Stock In Hand", "Stock Received But Not Billed", "Creditors", "Cash"]
        marks = [Mark(g.page.locator(".tree-link:visible").filter(has_text=n).first, str(i))
                 for i, n in enumerate(names, 1)]
        g.shot("coa", marks, crop=[g.page.locator(".page-head:visible").first,
                                   g.page.locator(".tree:visible").first], scroll=False,
               title="Chart of Accounts after the cycle", caption="Chart of Accounts after the full cycle: Stock In Hand holds the 5,000 of pens, "
                       "Stock Received But Not Billed and Creditors are back to zero, and Cash went down by 5,000.")
    finally:
        g.page.set_viewport_size({"width": 1440, "height": 900})


def pencil_docs(g: Guide, doctype: str, **filters) -> list[str]:
    """Names of submitted Pencil Factory documents, oldest first."""
    flt = [["supplier", "=", "Pencil Factory"], ["docstatus", "=", 1]] + [[k, "=", v] for k, v in filters.items()]
    r = g.ctx.request.get(f"{BASE_URL}/api/resource/{doctype}", params={
        "filters": json.dumps(flt), "order_by": "creation asc", "limit_page_length": 50})
    return [d["name"] for d in r.json()["data"]]


def gl_for_account(g: Guide, account: str):
    g.goto("/app/query-report/General Ledger")
    g.settle(2000)
    g.js("(a) => frappe.query_report.set_filter_value('account', [a])", account)
    g.settle(2500)
    g.page.locator(".dt-row:visible").first.wait_for()


def s6_partial(g: Guide):
    # A second Purchase Order — create the supplier and the item from the link fields.
    g.goto("/app/purchase-order/new")
    inp = g.input("supplier")
    g.type_link(inp, "Pencil Factory")
    create = g.dropdown_option("Create a new Supplier")
    g.shot("po2-create-supplier", [Mark(g.field("supplier"), "1"), Mark(create, "2")],
           title="New supplier from the Supplier field", caption="A new supplier can also be created straight from the Supplier field.")
    create.click()
    g.settle(800)
    g.set_value("supplier_name", "Pencil Factory")
    g.button("Save").click()
    g.settle(1500)
    today = g.js("() => frappe.datetime.str_to_user(frappe.datetime.get_today())")
    g.set_value("schedule_date", today)
    g.page.keyboard.press("Escape")
    cell = g.grid_cell("items", 1, "item_code")
    cell.click()
    g.type_link(cell.locator("input:visible").first, "Pencil")
    g.dropdown_option("Create a new Item").click()
    g.settle(800)
    g.set_value("item_code", "Pencil")
    g.set_link("item_group", "Products")
    g.button("Save").click()
    g.settle(1200)
    g.set_grid("items", 1, "qty", 800)
    g.set_grid("items", 1, "rate", 5)
    g.page.keyboard.press("Escape")
    g.save()
    g.submit()
    po2 = g.docname()

    # Change the submitted order: 800 -> 1,000.
    g.top()
    upd = g.page.locator(".page-head:visible button").filter(has_text=re.compile(r"^\s*Update Items\s*$")).first
    g.shot("po2-update-items-btn", [Mark(upd, "1")], title="Update Items",
           caption="The supplier offers the full batch of 1,000. A submitted order can still be changed with "
                   "\\textbf{Update Items}, as long as nothing has been received or billed.")
    upd.click()
    g.settle(1000)
    dlg = g.page.locator(".modal.show .modal-content").last
    qty = dlg.locator('.grid-row[data-idx="1"] [data-fieldname="qty"]').first
    qty.click()
    qi = qty.locator("input:visible").first
    qi.fill("1000")
    qi.press("Tab")
    g.settle()
    g.shot("po2-update-items", [Mark(qty, "1"), Mark(g.button("Update"), "2")], crop=dlg,
           title="Changing the quantity", caption="Change the quantity to 1,000 and click \\textbf{Update}.")
    g.button("Update").click()
    g.settle(2000)

    # Bill in two parts.
    g.open_group("Create"); g.group_item("Purchase Invoice").click(); g.settle(1500)
    g.set_grid("items", 1, "qty", 600)
    g.page.keyboard.press("Escape")
    g.field("items").scroll_into_view_if_needed()
    g.shot("pi2-partial", [Mark(g.grid_cell("items", 1, "qty"), "1")], title="The first supplier invoice",
           caption="The supplier bills 600 pencils first (3,000).")
    g.save(); g.submit()
    g.open_group("Create"); g.group_item("Payment").click(); g.settle(1500)
    g.set_link("mode_of_payment", "Cash")
    g.save(); g.submit()

    g.goto(f"/app/purchase-order/{po2}")
    g.top()
    g.shot("po2-partly-billed", [Mark(g.status(), "1")], title="Purchase Order partly billed",
           caption="The order knows that only part of it has been billed.")
    g.open_group("Create"); g.group_item("Purchase Invoice").click(); g.settle(1500)
    g.field("items").scroll_into_view_if_needed()
    g.shot("pi3-rest", [Mark(g.grid_cell("items", 1, "qty"), "1")], title="The second supplier invoice",
           caption="The second invoice from the order is pre-filled with the 400 pencils not yet billed (2,000).")
    g.save(); g.submit()

    # Pay the second invoice in instalments: 1,000 now.
    g.open_group("Create"); g.group_item("Payment").click(); g.settle(1500)
    g.set_link("mode_of_payment", "Cash")
    g.set_value("paid_amount", 1000)
    g.field("paid_amount").scroll_into_view_if_needed()
    g.shot("pe-partial", [Mark(g.field("paid_amount"), "1")], title="Paying part of an invoice",
           caption="We pay only 1,000 of the 2,000 now: change \\textbf{Paid Amount}.")
    g.save(); g.submit()
    pi3 = pencil_docs(g, "Purchase Invoice", is_return=0)[1]
    g.goto(f"/app/purchase-invoice/{pi3}")
    g.top()
    g.shot("pi3-partly-paid", [Mark(g.status(), "1")], title="Invoice partly paid",
           caption="The second invoice is \\textbf{Partly Paid}: we still owe 1,000.")

    # Receive in parts: 900 now.
    g.goto(f"/app/purchase-order/{po2}")
    g.open_group("Create"); g.group_item("Purchase Receipt").click(); g.settle(1500)
    g.set_grid("items", 1, "qty", 900)
    g.page.keyboard.press("Escape")
    g.shot("pr2-partial", [Mark(g.grid_cell("items", 1, "qty"), "1")],
           title="Partial receipt: 900 of 1,000", caption="Only 900 of the 1,000 pencils arrive with the first delivery.")
    g.save(); g.submit()

    g.goto("/app/purchase-order")
    row = g.page.locator(".list-row-container:visible, .list-row:visible").filter(has_text="Pencil Factory").first
    g.shot("po-list-partial", [Mark(row, "1")], crop="main",
           title="Purchase Order 90\\% received", caption="The second Purchase Order is fully billed but still \\textbf{To Receive}: 90\\% has arrived.")

    # The supplier won't bill us for rejected goods, so they must not count as "to be billed".
    g.goto("/app/buying-settings")
    opt = g.reveal("bill_for_rejected_quantity_in_purchase_invoice")
    g.set_check("bill_for_rejected_quantity_in_purchase_invoice", False)
    g.shot("buying-settings-rejected", [Mark(opt, "1")],
           title="Rejected goods are not billed",
           caption="Search for \\textbf{Buying Settings} and untick \\textbf{Bill for rejected quantity in Purchase "
                   "Invoice}: rejected goods go back to the supplier, so nobody will bill us for them. Save.")
    g.save()

    # The rest: 50 accepted, 50 rejected.
    g.goto(f"/app/purchase-order/{po2}")
    g.open_group("Create"); g.group_item("Purchase Receipt").click(); g.settle(1500)
    g.field("items").scroll_into_view_if_needed()
    g.shot("pr3-prefilled", [Mark(g.grid_cell("items", 1, "qty"), "1")],
           title="Second receipt, pre-filled", caption="The next receipt is pre-filled with the 100 pencils still outstanding.")
    g.set_grid("items", 1, "qty", 50)
    g.set_grid("items", 1, "rejected_qty", 50)
    g.page.keyboard.press("Escape")
    g.set_link("rejected_warehouse", "Finished Goods")
    g.field("items").scroll_into_view_if_needed()
    g.shot("pr3-rejected",
           [Mark(g.grid_cell("items", 1, "qty"), "1"), Mark(g.grid_cell("items", 1, "rejected_qty"), "2")],
           title="Accepted and rejected quantities", caption="Accept 50 and reject 50. Accepted + rejected must equal the quantity delivered.")
    g.save(); g.submit()
    view_ledger(g, "Stock Ledger", "pr3-sle",
                title="Stock ledger: accepted and rejected pencils", caption="Stock Ledger: accepted and rejected pencils go into different warehouses.")


def s7_payable(g: Guide):
    g.goto("/app/purchase-invoice")
    g.settle(1200)
    g.shot("pi-list", [], crop="main", title="Purchase Invoice list",
           caption="The Purchase Invoice list shows each invoice's status: Paid, Partly Paid or Unpaid.")
    g.goto("/app/query-report/Accounts Payable")
    g.settle(2500)
    g.page.locator(".dt-row:visible").first.wait_for()
    g.shot("ap", [Mark(g.report_row("Pencil Factory", "Party"), "1", pad=-2)], crop=g.report_area(), scroll=False,
           within=g.page.locator(".dt-scrollable:visible").first, title="Accounts Payable",
           caption="\\textbf{Accounts Payable}: the second pencil invoice still has 1,000 open, with its age in days.")


def s8_return(g: Guide):
    r = g.ctx.request.get(f"{BASE_URL}/api/resource/Purchase Receipt", params={
        "filters": json.dumps([["Purchase Receipt Item", "rejected_qty", ">", 0], ["docstatus", "=", 1], ["is_return", "=", 0]]),
        "limit_page_length": 1})
    pr = r.json()["data"][0]["name"]
    pi3 = pencil_docs(g, "Purchase Invoice", is_return=0)[1]
    po2 = pencil_docs(g, "Purchase Order")[0]

    # 1. The goods: return the rejected pencils from the receipt.
    g.goto(f"/app/purchase-receipt/{pr}")
    g.top()
    btn = g.open_group("Create")
    item = g.group_item("Purchase Return")
    g.shot("pr3-create-return", [Mark(g.status(), "1"), Mark(btn, "2"), Mark(item, "3")],
           title="Creating a Purchase Return",
           caption="The receipt is \\badge{1} \\textbf{Completed}. To send the rejected 50 back: \\badge{2} "
                   "\\textbf{Create} $\\rightarrow$ \\badge{3} \\textbf{Purchase Return}.")
    item.click()
    g.page.wait_for_timeout(1000)
    chk = g.page.locator(".modal.show .frappe-control[data-fieldname='return_for_rejected_warehouse']").first
    make = g.button("Make Return Entry")
    g.shot("pr-return-prompt", [Mark(chk, "1"), Mark(make, "2")], crop=g.page.locator(".modal.show .modal-content").last,
           title="Return from the rejected warehouse",
           caption="Keep \\badge{1} \\textbf{Return Qty from Rejected Warehouse} ticked and click \\badge{2} "
                   "\\textbf{Make Return Entry}.")
    make.click()
    g.settle(2500)
    g.field("items").scroll_into_view_if_needed()
    g.shot("pr-return-items", [Mark(g.grid_cell("items", 1, "qty"), "1"), Mark(g.grid_cell("items", 1, "warehouse"), "2")],
           title="The Purchase Return",
           caption="A Purchase Return is a Purchase Receipt with a \\badge{1} \\textbf{negative} quantity, taken "
                   "from \\badge{2} the rejected warehouse.")
    g.save(); g.submit()
    view_ledger(g, "Stock Ledger", "pr-return-sle", title="Purchase Return: stock ledger",
                caption="Stock Ledger: the 50 rejected pencils leave the rejected warehouse. Their value is 0, so the "
                        "return makes no accounting entries.")

    # 2. The money: a Debit Note against the invoice we still owe on.
    g.goto(f"/app/purchase-invoice/{pi3}")
    g.top()
    btn = g.open_group("Create")
    item = g.group_item("Return / Debit Note")
    g.shot("pi-create-debit-note", [Mark(btn, "1"), Mark(item, "2")], title="Creating a Debit Note",
           caption="Open the invoice we still owe 1,000 on: \\textbf{Create} $\\rightarrow$ \\textbf{Return / Debit Note}.")
    item.click()
    g.settle(1500)
    g.set_grid("items", 1, "qty", -50)
    g.page.keyboard.press("Escape")
    g.settle()
    g.set_check("update_outstanding_for_self", False)
    g.top()
    g.shot("dn-header", [Mark(g.field("is_return"), "1"), Mark(g.field("return_against"), "2"),
                         Mark(g.field("update_outstanding_for_self"), "3")],
           title="Debit Note",
           caption="A Debit Note is a Purchase Invoice with \\badge{1} \\textbf{Is Return (Debit Note)} ticked and "
                   "\\badge{2} \\textbf{Return Against} the original invoice. Untick \\badge{3} \\textbf{Update "
                   "Outstanding for Self}, so the credit reduces what we owe on that invoice.")
    g.field("items").scroll_into_view_if_needed()
    g.shot("dn-items", [Mark(g.grid_cell("items", 1, "qty"), "1")], title="Debit Note quantity",
           caption="Only the 50 rejected pencils: $-50 \\times 5 = -250$. Leave \\textbf{Update Stock} unticked "
                   "--- the goods already went back with the Purchase Return.")
    g.save(); g.dismiss_message()
    g.submit(); g.dismiss_message()
    view_ledger(g, "Accounting Ledger", "dn-gl", rows=["Creditors", "Stock Received But"],
                title="Debit Note: ledger entries",
                caption="The Debit Note clears the 250 left in \\textbf{Stock Received But Not Billed} and lowers "
                        "\\textbf{Creditors}: we owe the supplier 250 less.")

    g.goto(f"/app/purchase-invoice/{pi3}")
    g.top()
    g.field("outstanding_amount").scroll_into_view_if_needed() if g.field("outstanding_amount").count() else None
    marks = [Mark(g.status(), "1")]
    if g.field("outstanding_amount").count():
        marks.append(Mark(g.field("outstanding_amount"), "2"))
    g.shot("pi3-after-debit-note", marks, title="Invoice after the Debit Note",
           caption="The original invoice now has only 750 outstanding (1,000 $-$ 250).")

    # 3. The order: close it.
    g.goto(f"/app/purchase-order/{po2}")
    g.top()
    btn = g.open_group("Status")
    close = g.group_item("Close")
    g.shot("po2-close", [Mark(g.status(), "1"), Mark(btn, "2"), Mark(close, "3")], title="Closing the Purchase Order",
           caption="After the return the order is \\badge{1} \\textbf{To Receive} again: 50 pencils never arrived in "
                   "good condition. We won't receive them, so \\badge{2} \\textbf{Status} $\\rightarrow$ \\badge{3} "
                   "\\textbf{Close}.")
    close.click()
    g.settle(1500)

    gl_for_account(g, "Stock Received But Not Billed - IE")
    g.shot("gl-srbnb", [], crop=g.report_area(), scroll=False, title="Stock Received But Not Billed is clear",
           caption="The General Ledger filtered by \\textbf{Stock Received But Not Billed}: every receipt and every "
                   "invoice has been matched. The balance is zero.")


SECTIONS = [s1_supplier, s2_purchase_order, s2b_print, s3_purchase_invoice, s4_payment,
            s5_purchase_receipt, s5b_chart_of_accounts, s6_partial, s7_payable, s8_return]

if __name__ == "__main__":
    run_chapter(TOPIC, "T03_purchase", START, SECTIONS, sys.argv[1:])

"""Chapter 02 — Accounting. Captures every screenshot used in
erpnext_latex/T02_accounting/T02_accounting.tex.

    uv run erpnext_guide/capture/T02_accounting.py              # restore START, capture, checkpoint T02_C01..
    uv run erpnext_guide/capture/T02_accounting.py --from 4     # restore T02_C03_*, run sections 4..end
    uv run erpnext_guide/capture/T02_accounting.py --no-restore # capture on the current site state, save nothing
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import json  # noqa: E402

from erpguide import BASE_URL, Guide, Mark, run_chapter, view_ledger  # noqa: E402

TOPIC = 2
START = "T01_C06_user"  # last checkpoint of Chapter 01

# Journal entries are found again later by an account only they use.
R_JOHN = "John - IE"
R_SALARY = "Salary - IE"
R_SERVICE = "Service - IE"


# ── helpers ──────────────────────────────────────────────────────────────────
def dock_item(g: Guide, title: str):
    return g.page.locator(f'.dock [title="{title}"]:visible, .dock [aria-label="{title}"]:visible').first


def tree_node(g: Guide, label: str):
    """A node in a tree view whose text starts with `label` (e.g. 'Equity' matches 'Equity - IE')."""
    return g.page.locator(".tree-link:visible").filter(
        has=g.page.locator(".tree-label", has_text=re.compile(rf"^\s*{re.escape(label)}\b"))).first


def open_coa(g: Guide, expand=()):
    g.goto("/app/account/view/tree")
    g.settle(1500)
    for label in expand:
        tree_node(g, label).click()
        g.settle(600)


def add_row(g: Guide, table: str):
    g.field(table).locator(".grid-add-row:visible").first.click()
    g.settle()


def journal_entry(g: Guide, rows: list[tuple[str, float, float]], shot: str | None = None,
                  title: str = "", caption: str = "", submit: bool = True) -> str:
    """Create a Journal Entry. rows = [(account, debit, credit), ...]."""
    g.goto("/app/journal-entry/new")
    for i, (acc, dr, cr) in enumerate(rows, 1):
        if i > 1 and not g.field("accounts").locator(f'.grid-row[data-idx="{i}"]').count():
            add_row(g, "accounts")
        g.set_grid("accounts", i, "account", acc, link=True)
        if dr:
            g.set_grid("accounts", i, "debit_in_account_currency", dr)
        if cr:
            g.set_grid("accounts", i, "credit_in_account_currency", cr)
    g.page.keyboard.press("Escape")
    if shot:
        g.field("accounts").scroll_into_view_if_needed()
        n = len(rows)
        marks = [Mark(g.field("accounts").locator(f'.grid-row[data-idx="{i}"]').first, str(i), pad=-1)
                 for i in range(1, n + 1)]
        g.shot(shot, marks, title=title, caption=caption)
    g.save()
    if submit:
        g.submit()
    return g.docname()


def je_by_account(g: Guide, account: str, docstatus: int = 1) -> str:
    """Oldest Journal Entry with a line on `account` (User Remark is hidden in v16)."""
    r = g.ctx.request.get(f"{BASE_URL}/api/resource/Journal Entry", params={
        "filters": json.dumps([["Journal Entry Account", "account", "=", account],
                               ["Journal Entry", "docstatus", "=", docstatus]]),
        "order_by": "creation asc", "limit_page_length": 1})
    return r.json()["data"][0]["name"]


def open_report(g: Guide, name: str):
    g.goto(f"/app/query-report/{name}")
    g.settle(2000)
    g.page.locator(".dt-row:visible").first.wait_for()


# ── sections ─────────────────────────────────────────────────────────────────
def s1_chart_of_accounts(g: Guide):
    g.goto("/desk/accounting")
    item = g.sidebar("Chart of Accounts")
    g.shot("accounts-sidebar", [Mark(dock_item(g, "Accounts"), "1"), Mark(item, "2")], crop="full",
           title="Opening the Chart of Accounts",
           caption="\\textbf{Accounts} in the dock $\\rightarrow$ \\textbf{Chart of Accounts}.")
    item.click()
    g.settle(1500)
    roots = ["Application of Funds", "Source of Funds", "Equity", "Income", "Expenses"]
    g.shot("coa-roots", [Mark(tree_node(g, r), str(i)) for i, r in enumerate(roots, 1)], crop="full",
           title="The five root types",
           caption="Every account belongs to one of five groups: \\badge{1} Assets, \\badge{2} Liabilities, "
                   "\\badge{3} Equity, \\badge{4} Income and \\badge{5} Expenses.")

    g.page.set_viewport_size({"width": 1440, "height": 1300})
    try:
        open_coa(g, ["Expenses", "Direct Expenses", "Indirect Expenses"])
        g.shot("coa-expenses", [Mark(tree_node(g, "Direct Expenses"), "1"), Mark(tree_node(g, "Indirect Expenses"), "2")],
               crop=[g.page.locator(".page-head:visible").first, g.page.locator(".tree:visible").first], scroll=False,
               title="Direct and indirect expenses",
               caption="\\badge{1} Direct expenses are the cost of the goods you sell. \\badge{2} Indirect "
                       "expenses are the cost of running the business: rent, salaries, utilities \\ldots")
    finally:
        g.page.set_viewport_size({"width": 1440, "height": 900})


def s2_first_journal(g: Guide):
    g.goto("/desk/accounting")
    item = g.sidebar("Journal Entry")
    item.click()
    g.settle(1200)
    g.shot("je-list", [Mark(g.primary(), "1")], crop="full",
           title="Journal Entry list",
           caption="Accounts $\\rightarrow$ \\textbf{Journal Entry}. The list is empty. Click \\textbf{Add Journal Entry}.")
    g.primary().click()
    g.settle(1200)
    g.shot("je-new", [Mark(g.field("voucher_type"), "1"), Mark(g.field("posting_date"), "2"),
                      Mark(g.field("accounts"), "3")],
           title="New Journal Entry",
           caption="A new Journal Entry. \\badge{1} Entry Type stays \\textbf{Journal Entry}, \\badge{2} the "
                   "posting date is today, and \\badge{3} the debits and credits go into the accounts table.")

    # Row 1: credit Capital Stock
    g.set_grid("accounts", 1, "account", "Capital Stock", link=True)
    g.set_grid("accounts", 1, "credit_in_account_currency", 30000)
    g.page.keyboard.press("Escape")
    add_row(g, "accounts")
    g.set_grid("accounts", 2, "account", "Cash", link=True)
    g.page.keyboard.press("Escape")
    g.settle()
    row2_debit = g.grid_cell("accounts", 2, "debit_in_account_currency")
    g.shot("je-capital-rows", [Mark(g.field("accounts").locator('.grid-row[data-idx="1"]').first, "1", pad=-1),
                               Mark(g.field("accounts").locator('.grid-row[data-idx="2"]').first, "2", pad=-1),
                               Mark(row2_debit, "3")],
           title="Investment: Capital Stock and Cash",
           caption="\\badge{1} Credit \\textbf{Capital Stock} 30,000 (equity goes up). \\badge{2} Add a row for "
                   "\\textbf{Cash}: \\badge{3} ERPNext fills in the debit that balances the entry.")
    g.save()
    g.top()
    g.shot("je-draft", [Mark(g.status(), "1"), Mark(g.primary(), "2")],
           title="Journal Entry draft",
           caption="Saved as \\textbf{Draft}: nothing is posted yet. Click \\textbf{Submit} to post it.")
    g.submit(confirm_shot="je-submit-confirm", caption="ERPNext asks you to confirm. A submitted entry can't be edited.")
    g.top()
    g.shot("je-submitted", [Mark(g.status(), "1")],
           title="Journal Entry submitted", caption="The entry is \\textbf{Submitted} and now counts in the ledgers.")

    timeline = g.page.locator(".new-timeline:visible, .form-timeline:visible, .timeline-items:visible").first
    timeline.scroll_into_view_if_needed()
    g.page.wait_for_timeout(300)
    comment = g.page.locator(".comment-box:visible, .form-comment-box:visible, .comment-input-wrapper:visible").first
    g.shot("je-activity", [Mark(comment, "1"), Mark(timeline, "2")], scroll=False,
           title="Comments and activity",
           caption="At the bottom of every document: \\badge{1} add a comment for your colleagues, and "
                   "\\badge{2} the activity log of who created, changed and submitted it.")


def s3_john(g: Guide):
    open_coa(g, ["Equity"])
    eq = tree_node(g, "Equity")
    more = g.page.locator(".tree-link.selected:visible .tree-more-btn").first
    more.click()
    g.page.wait_for_timeout(500)
    add = g.group_item("Add Child")
    g.shot("coa-equity", [Mark(eq.locator(".tree-label").first, "1"), Mark(more, "2"), Mark(add, "3")], crop="full",
           title="Adding an equity account",
           caption="Click the \\badge{1} \\textbf{Equity} group, open its \\badge{2} \\textbf{\\ldots} menu "
                   "and choose \\badge{3} \\textbf{Add Child}.")
    add.click()
    g.settle(800)
    g.set_value("account_name", "John")
    g.set_select("account_type", "Equity")
    create = g.button("Create New")
    g.shot("coa-new-john", [Mark(g.field("account_name"), "1"), Mark(g.field("account_type"), "2"), Mark(create, "3")],
           crop=g.page.locator(".modal.show .modal-content").last,
           title="New account: John",
           caption="Name the account \\texttt{John} and set \\badge{2} \\textbf{Account Type} to \\textbf{Equity}.")
    create.click()
    g.settle(1500)

    journal_entry(g, [("John", 0, 20000), ("Cash", 20000, 0)], shot="je-john",
                  title="Investment from John",
                  caption="John invests 20,000 more: \\badge{1} credit \\textbf{John}, \\badge{2} debit \\textbf{Cash}.")


def s4_general_ledger(g: Guide):
    g.page.set_viewport_size({"width": 1440, "height": 1300})
    try:
        open_coa(g, ["Application of Funds", "Current Assets", "Cash In Hand", "Equity"])
        names = ["Cash", "Capital Stock", "John"]
        g.shot("coa-balances", [Mark(tree_node(g, n), str(i)) for i, n in enumerate(names, 1)],
               crop=[g.page.locator(".page-head:visible").first, g.page.locator(".tree:visible").first], scroll=False,
               title="Chart of Accounts with balances",
               caption="Back in the Chart of Accounts the balances are no longer zero: \\badge{1} Cash 50,000, "
                       "\\badge{2} Capital Stock 30,000 and \\badge{3} John 20,000.")
    finally:
        g.page.set_viewport_size({"width": 1440, "height": 900})

    open_report(g, "General Ledger")
    g.shot("gl", [Mark(g.report_row("Capital Stock"), "1", pad=-2), Mark(g.report_row("Cash"), "2", pad=-2)],
           crop=g.report_area(), scroll=False, within=g.page.locator(".dt-scrollable:visible").first,
           title="General Ledger",
           caption="Search for \\textbf{General Ledger}. Every entry appears as a debit line and a credit line.")
    vno = g.page.locator(".dt-row-header .dt-cell:visible").filter(has_text=re.compile(r"^\s*Voucher No\s*$")).first
    if vno.count():
        vno.scroll_into_view_if_needed()
        g.shot("gl-voucher", [Mark(vno, "1")], crop=g.report_area(), scroll=False,
               title="Voucher No column",
               caption="Scroll right: \\textbf{Voucher No} links each line back to the document that posted it.")

    je = je_by_account(g, R_JOHN)
    g.goto(f"/app/journal-entry/{je}")
    view_ledger(g, "Ledger", "je-john-gl", rows=["John", "Cash"], back=False,
                title="Ledger of one Journal Entry",
                caption="From a submitted document, the ledger opens filtered to that document only.")
    vf = g.page.locator('.page-form [data-fieldname="voucher_no"]:visible').first
    g.shot("gl-filter", [Mark(vf, "1")], crop=g.report_area(), scroll=False,
           title="The voucher filter",
           caption="The \\badge{1} \\textbf{Voucher No} filter is why only two lines show. Clear it to see everything again.")
    vf.locator("input").first.fill("")
    vf.locator("input").first.press("Tab")
    g.settle(2000)

    menu = g.page.locator(".page-head:visible .menu-btn-group button, .page-head:visible button[aria-label='Menu']").first
    menu.click()
    g.page.wait_for_timeout(400)
    exp = g.group_item("Export")
    g.shot("gl-export", [Mark(menu, "1"), Mark(exp, "2")], crop="full",
           title="Exporting a report",
           caption="Every report can be exported: \\badge{1} the \\textbf{\\ldots} menu $\\rightarrow$ \\badge{2} "
                   "\\textbf{Export} (Excel or CSV).")
    g.page.keyboard.press("Escape")


def summary(g: Guide, label: str):
    """A summary card at the top of a financial report, e.g. 'Total Asset'."""
    return g.page.locator(".report-summary:visible .summary-item").filter(has_text=label).first


def refresh_button(g: Guide):
    return g.page.locator(".page-head:visible button[title*='Refresh' i], .page-head:visible button[aria-label*='Refresh' i], "
                          ".page-head:visible button:has(use[href*='refresh'])").first


def s5_balance_sheet(g: Guide):
    open_report(g, "Balance Sheet")
    marks = [Mark(summary(g, "Total Asset"), "1"), Mark(summary(g, "Total Equity"), "2")]
    if refresh_button(g).count():
        marks.append(Mark(refresh_button(g), "3"))
    g.shot("bs-1", marks, crop="full", scroll=False,
           title="Balance Sheet after the investments",
           caption="Search for \\textbf{Balance Sheet}. \\badge{1} Total assets (the cash) equal \\badge{2} "
                   "total equity (the investors' money). If a report looks out of date, click \\badge{3} Refresh.")


def s6_expense_income(g: Guide):
    journal_entry(g, [("Office Rent", 500, 0), ("Cash", 0, 500)], shot="je-rent",
                  title="Paying office rent",
                  caption="Office rent 500: \\badge{1} debit the expense \\textbf{Office Rent}, \\badge{2} credit \\textbf{Cash}.")
    journal_entry(g, [("Salary", 200, 0), ("Cash", 0, 200)], shot="je-salary",
                  title="Paying a salary",
                  caption="Salary 200: \\badge{1} debit \\textbf{Salary}, \\badge{2} credit \\textbf{Cash}.")
    open_report(g, "Balance Sheet")
    g.shot("bs-2", [Mark(summary(g, "Provisional Profit"), "1")], crop="full", scroll=False,
           title="Balance Sheet with a loss",
           caption="After two expenses the balance sheet shows a \\badge{1} provisional loss of 700.")
    journal_entry(g, [("Service", 0, 2000), ("Cash", 2000, 0)], shot="je-service",
                  title="Service income",
                  caption="A service sold for cash: \\badge{1} credit the income \\textbf{Service}, \\badge{2} debit \\textbf{Cash}.")
    open_report(g, "Balance Sheet")
    g.shot("bs-3", [Mark(summary(g, "Provisional Profit"), "1")], crop="full", scroll=False,
           title="Balance Sheet with a profit",
           caption="With the income the period now shows a \\badge{1} profit of 1,300.")


def s7_reports(g: Guide):
    open_report(g, "Trial Balance")
    g.shot("trial-balance", [], crop="full", title="Trial Balance",
           caption="\\textbf{Trial Balance}: opening balance, debits, credits and closing balance of every account.")
    open_report(g, "Profit and Loss Statement")
    g.shot("pnl", [Mark(g.report_row("Service"), "1", pad=-2)], crop="full", scroll=False,
           title="Profit and Loss Statement",
           caption="\\textbf{Profit and Loss Statement}: income minus expenses for the period.")
    g.goto("/app/query-report/Accounts Receivable")
    g.settle(2000)
    g.shot("ar-empty", [], crop="full", title="Accounts Receivable (empty)",
           caption="\\textbf{Accounts Receivable} lists unpaid sales invoices by age. It is empty until Chapter 4.")


def s8_cancel_amend_delete(g: Guide):
    # Cancel the service income entry ...
    je = je_by_account(g, R_SERVICE)
    g.goto(f"/app/journal-entry/{je}")
    cancel = g.page.locator(".page-head:visible button").filter(has_text=re.compile(r"^\s*Cancel\s*$")).first
    g.shot("je-cancel", [Mark(cancel, "1")], title="Cancel button",
           caption="Open the service income entry and click \\textbf{Cancel}.")
    cancel.click()
    yes = g.page.locator(".modal.show button:visible").filter(has_text=re.compile(r"^\s*Yes\s*$")).last
    yes.wait_for()
    yes.click()
    g.page.wait_for_function("() => cur_frm && cur_frm.doc.docstatus === 2")
    g.settle(1000)
    g.top()
    amend = g.page.locator(".page-head:visible button").filter(has_text=re.compile(r"^\s*Amend\s*$")).first
    g.shot("je-cancelled", [Mark(g.status(), "1"), Mark(amend, "2")], title="Cancelled entry",
           caption="The entry is \\textbf{Cancelled}: it stays in the system but no longer counts. "
                   "Click \\textbf{Amend} to make a corrected copy.")
    # ... and amend it to 2,500.
    amend.click()
    g.settle(1500)
    g.set_grid("accounts", 1, "credit_in_account_currency", 2500)
    g.set_grid("accounts", 2, "debit_in_account_currency", 2500)
    g.page.keyboard.press("Escape")
    g.shot("je-amend", [Mark(g.grid_cell("accounts", 1, "credit_in_account_currency"), "1"),
                        Mark(g.grid_cell("accounts", 2, "debit_in_account_currency"), "2")],
           title="Amending the entry",
           caption="The copy has the same lines. Change the amount on both lines to 2,500.")
    g.save()
    g.submit()
    af = g.field("amended_from")
    af.scroll_into_view_if_needed()
    g.shot("je-amended-from", [Mark(af, "1")], title="Amended From",
           caption="The new entry remembers which cancelled entry it replaces (\\textbf{Amended From}).")

    # Try to delete the salary entry.
    sal = je_by_account(g, R_SALARY)
    g.goto(f"/app/journal-entry/{sal}")

    def open_menu():
        btn = g.page.locator(".page-head:visible .menu-more-button").first
        btn.click()
        g.page.wait_for_timeout(500)
        return btn

    def try_delete(dialog_shot=None, result_shot=None):
        """Menu → Delete → confirm. v16 asks 'Delete All Documents' when GL Entries are linked.
        dialog_shot / result_shot: (name, title, caption) for the confirm dialog and what follows."""
        open_menu()
        g.group_item("Delete").click()
        g.page.wait_for_timeout(800)
        dlg = g.page.locator(".modal.show .modal-content:visible").last
        btn = g.page.locator(".modal.show button:visible").filter(
            has_text=re.compile(r"^\s*(Yes|Delete All|Delete)\s*$")).last
        if dialog_shot:
            g.shot(dialog_shot[0], [Mark(btn, "1")], crop=dlg, title=dialog_shot[1], caption=dialog_shot[2])
        btn.click()
        g.settle(2000)
        if result_shot:
            msg = g.page.locator(".modal.show .modal-content:visible").last
            g.shot(result_shot[0], [], crop=msg, title=result_shot[1], caption=result_shot[2])
            g.page.keyboard.press("Escape")
            g.settle()

    btn = open_menu()
    menu = g.page.locator(".es-menu[role=menu]:visible").last
    g.shot("je-menu-submitted", [Mark(btn, "1"), Mark(menu, "2")], crop="full",
           title="No Delete on a submitted entry",
           caption="The \\textbf{\\ldots} menu of a submitted entry has no \\textbf{Delete}: submitted documents "
                   "can only be cancelled.")
    g.page.keyboard.press("Escape")
    g.settle()
    g.page.locator(".page-head:visible button").filter(has_text=re.compile(r"^\s*Cancel\s*$")).first.click()
    g.page.locator(".modal.show button:visible").filter(has_text=re.compile(r"^\s*Yes\s*$")).last.click()
    g.page.wait_for_function("() => cur_frm && cur_frm.doc.docstatus === 2")
    g.settle(1000)
    try_delete(("je-delete-linked", "Delete All Documents",
                "After cancelling, \\textbf{Delete} appears in the menu. The entry's ledger lines (GL Entries) "
                "point to it, so ERPNext offers to delete them too: \\badge{1} \\textbf{Delete All}."),
               ("je-delete-refused", "Deletion refused",
                "Not allowed: deleting ledger lines is switched off in Accounts Settings."))

    # The setting that allows it ...
    g.goto("/app/accounts-settings")
    cb = g.field("delete_linked_ledger_entries")
    if not cb.is_visible():
        for t in g.js("() => [...document.querySelectorAll('.form-tabs .nav-link')].map(e => e.innerText.trim())"):
            g.open_tab(t)
            if g.field("delete_linked_ledger_entries").count():
                break
        cb = g.field("delete_linked_ledger_entries")
    g.set_check("delete_linked_ledger_entries", True)
    g.shot("accounts-settings-delete", [Mark(cb, "1")], title="Allowing deletion",
           caption="Search for \\textbf{Accounts Settings} and tick \\textbf{Delete Accounting and Stock Ledger "
                   "entries on deletion of transaction}. Save.")
    g.save()

    g.goto(f"/app/journal-entry/{sal}")
    try_delete()
    g.goto("/app/journal-entry")
    g.settle(1000)
    g.shot("je-list-after", [], crop="main", title="Journal Entry list after the changes",
           caption="The salary entry is gone. The cancelled service entry is still listed, next to its amended copy.")

    # ... and switch it off again.
    g.goto("/app/accounts-settings")
    for t in g.js("() => [...document.querySelectorAll('.form-tabs .nav-link')].map(e => e.innerText.trim())") or [None]:
        if g.field("delete_linked_ledger_entries").count():
            break
        if t:
            g.open_tab(t)
    g.set_check("delete_linked_ledger_entries", False)
    g.save()


SECTIONS = [s1_chart_of_accounts, s2_first_journal, s3_john, s4_general_ledger, s5_balance_sheet,
            s6_expense_income, s7_reports, s8_cancel_amend_delete]

if __name__ == "__main__":
    run_chapter(TOPIC, "T02_accounting", START, SECTIONS, sys.argv[1:])

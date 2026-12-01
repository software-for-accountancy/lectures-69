# Chapter 02 — Accounting (outline)

Source: `_transciptions/sa69_02_ERPNext - Accounting Module.en.txt` (after the setup part)
plus the first ~10% of `_transciptions/sa69_03_ERPNext - Purchase.en.txt`
(cancel / amend / delete).
Start snapshot: `T01_C06_user`  →  End snapshot: `T02_C08_cancel_amend_delete` (= T03 START)
Script: `erpnext_guide/capture/T02_accounting.py` (captured on v16.61)

## 1. Chart of Accounts
1. **Accounts** (dock) → **Chart of Accounts**.
2. The five root types: Assets, Liabilities, Equity, Income, Expenses.
3. Direct vs indirect: Direct Expenses (cost of goods) vs Indirect Expenses
   (rent, salary); same idea for Income.
   - Note box: real companies often have hundreds of accounts.

## 2. First Journal Entry: an investor puts in cash
1. Accounts → **Journal Entry** → Add Journal Entry.
2. Entry Type = Journal Entry; Posting Date = today.
3. Accounts table:
   - Row 1: Capital Stock (Equity), **Credit** 30,000
   - Row 2: Cash (Assets › Current Assets › Cash In Hand), **Debit** 30,000
     (the second row is pre-balanced automatically)
4. Save → status **Draft** (no effect on ledgers) → **Submit** → confirm.
   - Note box: Draft = keyed in; Submit = posted. One person can key in,
     another can submit.
5. Scroll to the bottom: the activity log shows who created and submitted;
   you can add a comment.

## 3. Add an account for one investor
1. Chart of Accounts → click the **Equity** group → its **⋯** menu →
   **Add Child** → New Account Name "John", Account Type = Equity → Create New.
   - Warnbox: the Account Type decides where an account can be picked
     later (some fields filter by type).
2. New Journal Entry: John **Credit** 20,000 / Cash **Debit** 20,000 →
   Save → Submit.

## 4. See the postings: General Ledger
1. Back on the Chart of Accounts: balances are no longer zero.
2. Accounting → **General Ledger**: every posting is a debit and a credit;
   the **Voucher No** column links back to the Journal Entry.
3. From a Journal Entry: **View → Ledger** opens the General Ledger
   filtered to that voucher.
   - Warnbox: if the General Ledger looks nearly empty, check the filters
     at the top (voucher, dates, account). Remove the voucher filter to see
     everything.
4. ⋯ menu → **Export** → Excel/CSV (works for every report).

## 5. Balance Sheet
1. Search **Balance Sheet**: summary cards Total Asset 50,000 = Total Equity 50,000.
2. If numbers look stale, click the **Refresh** icon (reports are cached).

## 6. Expenses and income
1. Journal Entry: Office Rent **Debit** 500 / Cash **Credit** 500 → Submit.
2. Salary **Debit** 200 / Cash **Credit** 200 → Submit
   (tip: ⋯ menu → **New Journal Entry**, Ctrl+B, from any entry).
3. Balance Sheet → Refresh: a loss of 700 appears.
4. Journal Entry: Service (Income) **Credit** 2,000 / Cash **Debit** 2,000
   → Submit. Balance Sheet → Refresh: now a profit.
   - Note box: Journal Entry can post anything, but in practice most
     postings come from business documents (invoices, payments, receipts).
     The next chapters show this.

## 7. Other reports (tour)
1. Financial Reports: **Trial Balance**, **Profit and Loss Statement**,
   **Cash Flow**.
2. Receivables / Payables: **Accounts Receivable**, **Accounts Payable**
   with ageing columns (empty for now; Chapter 04a fills them).

## 8. Fixing mistakes: cancel, amend, delete
1. Open the Service entry (2,000) → **Cancel**. It stays in the list as
   Cancelled and no longer counts in the ledgers.
2. **Amend** → copy opens → change to 2,500 on both rows → Save → Submit.
   Bottom of the new entry: "Amended From" links to the cancelled one.
3. Salary entry: the ⋯ menu of a *submitted* entry has no **Delete** (v16).
   Cancel it → **Delete** appears → dialog **Delete All Documents** (lists the
   linked GL Entries) → **Delete All** → *Not permitted … GL Entry*.
4. Search **Accounts Settings** → tick
   **Delete Accounting and Stock Ledger entries on deletion of transaction**
   → Save. Delete → Delete All on the cancelled Salary entry: it works.
5. Untick the setting again → Save.
   - Warnbox: keep this off. Cancelled documents are your audit trail;
     only a System Manager can change the setting.

End state for T03 (verified): Cash 52,000; Capital Stock 30,000; John 20,000;
Service income 2,500; Office Rent 500. (T03 then pays 10,000 in cash.)
v16 note: Journal Entry **User Remark** is a hidden field, so the guide doesn't use it.

## Exercises
- Record a loan from a bank (Liability) and its first repayment.
- Create an account under Indirect Expenses (e.g. Electricity) and post to it.

## Checkpoints
`T02_C01_chart_of_accounts`, `T02_C02_first_journal`, `T02_C03_john`,
`T02_C04_general_ledger`, `T02_C05_balance_sheet`, `T02_C06_expense_income`,
`T02_C07_reports`, `T02_C08_cancel_amend_delete`


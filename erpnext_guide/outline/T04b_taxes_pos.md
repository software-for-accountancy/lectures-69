# Chapter 04b — Taxes, charges, POS and cost centers (outline)

Source: `_transciptions/sa69_04_ERPNext - Sales.en.txt` (second half)
Start snapshot: `T04a_C08_return`  →  End snapshot: `T04b_C09_period_closing` (= T05 START)
Script: `erpnext_guide/capture/T04b_taxes_pos.py` (captured on v16.61)

Everything here is stock ERPNext (no localisation app).

## 1. VAT on a sale, entered by hand
1. Chart of Accounts: find **VAT** under Liabilities › Duties and Taxes
   (Account Type = Tax).
2. New Sales Order: Pen Shop, Pen 1 @ ฿100.
3. **Sales Taxes and Charges** table → Add Row: Type **On Net Total**,
   Account Head **VAT**, Rate **7** → Grand Total 107 → Save → Submit.
   - Tip box: the Account Head list only shows accounts of type Tax,
     Chargeable, Income/Expense…; that's why Account Type matters (Ch. 02).
4. Create → Sales Invoice → Submit. Ledger: Dr Debtors 107 / Cr Sales 100
   / Cr VAT 7. Then Payment (107) and Delivery Note to finish the cycle.
   - Note box: VAT 7% in Thailand; other countries may have a sales tax
     charged only to the final consumer. ERPNext handles both as rows here.

## 2. Price already includes VAT
1. New Sales Order: Pen 1 @ ฿100; VAT row as above but tick
   **Is this Tax included in Basic Rate?** → net 93.46, VAT 6.54,
   Grand Total 100.
   - Tip box: the class typed `100*100/107` into the Rate field; fields
     accept arithmetic. The checkbox is the cleaner way.
   - Note box: Rounded Total / Rounding Adjustment; small differences go
     to the Round Off account.

## 3. Tax templates
1. Accounting → **Sales Taxes and Charges Template**: "Thailand Tax"
   (VAT 7%) was created by the setup wizard.
2. New SO for Pen Shop → pick the template in
   **Sales Taxes and Charges Template** → row is filled in → Submit →
   Sales Invoice → Submit.

## 4. VAT on a purchase
1. New Purchase Order: Pen Factory, Pen 1 @ ฿100; pick the purchase
   template (Purchase Taxes and Charges Template "Thailand Tax") → Submit.
2. Create → Purchase Invoice → Submit. Ledger:
   Dr Stock Received But Not Billed 100 / Dr VAT 7 / Cr Creditors 107.
   - Sales VAT is a credit (we owe the government); purchase VAT is a
     debit (offsets it).
3. Pay it (Create → Payment).
4. **General Ledger** filtered by Account = VAT: the sales and purchase
   VAT lines and the net balance to file.
   - Tip box: filters above the table run before the report is built;
     the column filters only filter what's shown.

## 5. Withholding tax (stock ERPNext: Tax Withholding Category)
Example: a cleaning company does a monthly service; we withhold 3%.
1. Chart of Accounts → Duties and Taxes → Add Child:
   "WHT Payable", Account Type **Tax**.
2. Indirect Expenses → Add Child: "Cleaning Expense".
3. Item → + Add: "Cleaning Service", Item Group Services,
   **Maintain Stock** unticked, Item Defaults → Expense Account =
   Cleaning Expense → Save.
   - Note box: non-stock items are placeholders for services; no stock
     ledger entries. Without the expense account the posting falls back to
     a default account (in class it landed on Marketing Expenses).
4. Accounting → **Tax Withholding Category** → + Add:
   Category Name "WHT 3% Services";
   Rates: From 1 Oct 2026 / To 30 Sep 2027 (the Thai fiscal year), Tax Withholding Rate 3,
   thresholds 0; Accounts: Company → WHT Payable → Save.
5. Supplier "Clean Co." (Company) → Tax Withholding Category =
   WHT 3% Services → Save.
6. Purchase Order: Clean Co., Cleaning Service 1 × ฿5,000 → Submit →
   Create → Purchase Invoice: **Consider for Tax Withholding** ticked
   (auto from supplier) → taxes table shows −150 to WHT Payable;
   outstanding 4,850 → Submit.
7. Ledger: Dr Cleaning Expense 5,000 / Cr Creditors 4,850 /
   Cr WHT Payable 150 (capture check: exact split of lines).
8. Create → Payment: 4,850 → Submit.
9. General Ledger filtered by WHT Payable: 150 owed to the government.
   - Warnbox: you may see people add a "−3%" row in Taxes and Charges
     instead. It produces the same numbers, but nothing reminds anyone to
     add it, and ERPNext doesn't know it's withholding.

### Concept page: one rule, three implementations (no screenshots)
Table comparing: manual −3% row / Tax Withholding Category (stock, designed
around India's TDS: rate per party, thresholds, on invoice or payment) /
localisation app (e.g. erpnext_thailand: rate per type of income, deducted
at payment, prints the 50 ทวิ certificate and PND reports).
Message: the ERP gives general building blocks; local law decides which fit;
localisation apps fill the gaps. Ask students what exists for their country.

## 6. Shipping charges
1. New SO: Pen Shop, Pen 1 @ ฿100, Thailand Tax template, plus a second
   row: Type **Actual**, Account Head **Service** (income), Amount 50.
   - Note box: shipping charged to a customer is income. "Freight and
     Forwarding Charges" is an expense account, for shipping *we* pay.
2. Create → Sales Invoice → Submit → ledger shows Cr Service 50.
3. Selling → **Shipping Rule** → + Add: Label "Flat Rate", Type Selling,
   Calculate Based On Fixed, Shipping Amount 50, Shipping Account Service,
   Cost Center Main → Save.
4. New SO → **Shipping Rule** = Flat Rate → row added automatically → Save.

## 7. Point of Sale
1. Customer "Walk-in Customer" (Individual).
2. Pencil has never been sold, so it has no selling price:
   Stock → **Item Price** → Pencil, Price List Standard Selling, ฿8.
3. Selling → **POS Profile** → + Add: "Cashier 1", Warehouse Stores,
   Customer = Walk-in Customer, Payment Methods: Cash (Default),
   **Applicable for Users**: Administrator, Write Off Account "Write Off",
   Write Off Cost Center Main → Save.
   - Note box: Applicable for Users is what stopped the class's second
     session from opening.
4. **POS Opening Entry** → + Add: POS Profile Cashier 1, Cashier
   Administrator, Opening Balance: Cash 5,000 → Submit.
5. Search "Point of Sale" (there's no menu link) → sell 2–3 orders
   (pens and pencils) → Checkout → Complete Order.
6. Menu → **Close the POS** → POS Closing Entry: expected cash shown;
   enter 100 less than expected → Submit. The difference goes to Write Off.
7. Look at one of the invoices it created: a Sales Invoice with
   **Include Payment (POS)** and **Update Stock** on, so one document posts
   income, payment and stock together. Accounting + Stock Ledger.
   - Note box: the same trick imports marketplace sales (one invoice per
     order covers billing, payment and delivery).
   - Capture check: confirm whether v16 creates POS Invoices (merged at
     closing) or Sales Invoices directly; adjust the text.

## 8. Cost centers
1. Accounting → **Chart of Cost Centers** → under the main cost center
   Add Child: "Department 1".
2. Purchase Order: Pen Factory, Pen 10 @ ฿100, **Cost Center** =
   Department 1 (Accounting Dimensions section) → Submit → Purchase
   Invoice → Payment → Purchase Receipt. The cost center carries through.
3. Sales Order: Pen Shop, Pen 10 @ ฿15, Cost Center Department 1 →
   Sales Invoice → Payment → Delivery Note.
4. **Profit and Loss** / Balance Sheet filtered by Cost Center
   Department 1: a loss for this department, without extra accounts.
   - Note box: **Project** is a second built-in dimension, for temporary
     things (R&D, a campaign). Same filter on every report.

## 9. Period Closing Voucher (look, don't submit)
1. Accounting → **Period Closing Voucher** → + Add: Transaction Date,
   Fiscal Year (Oct 2026–Sep 2027), Period Start/End, **Closing Account Head** = an Equity
   account (retained earnings) → Save as Draft.
2. Warnbox: submitting closes income and expense into equity and blocks
   new postings in that period. Don't submit it in your class site.
   Delete the draft.

## Exercises
- Sell with VAT and shipping in one order, then return one item.
- Pay another service supplier with withholding.
- Create Department 2, run a sale through it, compare the two in P&L.

## Checkpoints
`T04b_C01_vat_sales`, `T04b_C02_vat_included`, `T04b_C03_tax_template`, `T04b_C04_vat_purchase`,
`T04b_C05_withholding`, `T04b_C06_shipping`, `T04b_C07_pos`, `T04b_C08_cost_center`,
`T04b_C09_period_closing`

## What v16 actually does (found during capture)
- Tax Withholding Category needs a record **Name** besides Category Name; rates and
  accounts tables are required. On the Purchase Invoice the deduction shows as an
  "Actual" row to WHT Payable (−150); invoice total 4,850.
- Item **Default Expense Account** is in the Item Defaults row editor (Accounting tab).
- POS: POS Settings → Invoice Type defaults to **Sales Invoice**. POS Profile fields are
  spread over tabs (payment methods on Accounting, Applicable for Users on POS
  Configurations). Complete Order asks "Permanently Submit?"; the receipt has
  **New Order**. The Closing Entry records the cash difference (−100) in its
  Difference column; no Write Off GL posting was created.
- Cost centers: **Accounts Settings → Enable Accounting Dimensions** must be ticked
  (off by default; hides Cost Center/Project sections). The header cost center does
  **not** propagate to item rows (new rows take `Main`), and rows decide where income,
  COGS and stock post → set the cost center on each item row of SO, SI and DN.
  Department P&L shows a **profit of 50** (income 150, COGS 100) because FIFO values
  the sold pens at the oldest cost (10), not the 100 just paid.
- Period Closing Voucher shown unsaved (fiscal year, Retained Earnings).

## End state (verified)
Cash 39,248 Dr; Debtors 600 Dr; Stock In Hand 9,325 Dr; SRBNB 250 Dr; VAT 14 Cr;
WHT Payable 150 Cr; Capital Stock 30,000 Cr; John 20,000 Cr; Sales 3,734 Cr;
Service 2,550 Cr; COGS 1,525 Dr; Cleaning Expense 5,000 Dr; Office Rent 500 Dr.
Stock: Pen 360, Pencil 947 (Stores), Pencil 50 (rejected).
Accounting dimensions enabled; POS profile Cashier 1; cost center Department 1.

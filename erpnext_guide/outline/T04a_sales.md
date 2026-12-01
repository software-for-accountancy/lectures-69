# Chapter 04a — Sales cycle (outline)

Source: `_transciptions/sa69_04_ERPNext - Sales.en.txt` (first ~40% + returns)
Start snapshot: `T03_C08_partial_and_rejected`  →  End snapshot: `T04a_C08_return` (= T04b START)
Script: `erpnext_guide/capture/T04a_sales.py` (captured on v16.61)

Stock at start (from T03): Pen 500 @ ฿10; Pencil 950 accepted + 50 rejected (valued at 0).

## 0. The sales cycle (diagram, no screenshot)
- Mirror of the purchase cycle: Sales Order → (money) Sales Invoice →
  Payment Entry; Sales Order → (goods) Delivery Note.
- Sales Order touches no ledger. Quotation exists before it but is skipped.

## 1. What do we have, and what did it cost?
1. Stock → **Stock Summary**: Pen 500, Pencil 950 (+50 in the rejected warehouse).
2. Stock → **Stock Balance** report: one row per item × warehouse;
   **Valuation Rate** = average cost (Pen ฿10). Sell above it.

## 2. Sales Order
1. Selling → **Sales Order** → + Add.
2. Customer → "+ Create a new Customer" from the link field:
   "Pen Shop", type Company.
3. Delivery Date = today; Items: Pen, Qty 100, Rate 20 → 2,000.
4. Save → Submit. Print preview (same as PO in Ch. 03).

## 3. Sales Invoice
1. Sales Order → **Create → Sales Invoice** (fields pre-filled) → Save → Submit.
2. View → Accounting Ledger: Dr Debtors 2,000 / Cr Sales 2,000.

## 4. Payment Entry (receive)
1. Sales Invoice → **Create → Payment**: Payment Type = **Receive**,
   Mode of Payment = Cash, amount 2,000 → Submit.
2. Ledger: Dr Cash / Cr Debtors (one asset becomes another).

## 5. Delivery Note
1. Sales Order → **Create → Delivery Note**: qty 100 → Submit.
2. Accounting Ledger: Dr Cost of Goods Sold 1,000 / Cr Stock In Hand 1,000.
3. Stock Ledger: Pen −100, valuation ฿10 (FIFO / moving average note).
4. Recap diagram: Income → Debtors → Cash; Stock → COGS; profit 1,000.

## 6. When it isn't all at once: partial billing, payment, delivery
1. New Sales Order: Pen Shop, Pen 50 @ ฿20 → Submit.
2. **Update Items** on the submitted SO: change qty to 55 (allowed until
   billed; no cancel needed).
3. Create → Sales Invoice with qty **30** → Submit (600).
   SO shows % billed < 100.
4. SO → Create → Sales Invoice again: the remaining 25 is pre-filled → Submit (500).
5. Second invoice → Create → Payment: change Paid Amount to **400** → Submit.
   Invoice status "Partly Paid". Create → Payment again: 100 pre-filled → Submit.
6. SO → Create → Delivery Note with qty **30** → Submit. SO status still "To Deliver".
   - Note box: Payment Terms templates can split invoices automatically.
   - Tip box: use the **Connections** tab of a document to jump to the linked
     ones (list opens already filtered).

## 7. Who still owes us?
1. Sales Invoice list → **Report View** → add column **Outstanding Amount**
   (List View doesn't show it): the first invoice shows 600.
2. Accounting → **Accounts Receivable**: the same invoice with ageing.
3. Accounts Payable is empty (everything in Ch. 03 was paid).
4. Balance Sheet / Trial Balance / Cash Flow → Refresh: now with real sales.

## 8. Returns and credit notes
1. Open the first Delivery Note (100 pens) → **Create → Sales Return**:
   a Delivery Note with negative qty; set Pen **−5** → Submit.
   - Accounting Ledger: Dr Stock In Hand 50 / Cr COGS 50.
   - Stock Ledger: Pen +5.
2. Money back as a credit note: from the original Sales Invoice (2,000)
   → **Create → Return / Credit Note**: qty −5, Update Stock **off** (goods
   were already returned via the Delivery Note) → Submit.
   - The credit note is a Sales Invoice with **Is Return (Credit Note)**
     ticked and **Return Against** = the original invoice.
   - Ledger: Dr Sales 100 / Cr Debtors 100. The original invoice was
     already paid, so Pen Shop now has ฿100 credit (negative outstanding).
   - Capture check: confirm whether "Create → Credit Note" from the
     return Delivery Note sets Return Against; if it does, use that path
     instead (it's the one the class used).
3. Use the credit on the next sale:
   - New SO: Pen Shop, Pen 10 @ ฿20 → Submit → Create → Sales Invoice (200) → Submit.
   - Accounting → **Payment Reconciliation**: Party Type Customer, Party
     Pen Shop → **Get Unreconciled Entries** → allocate the credit note
     (100) against the new invoice → **Reconcile**.
   - New invoice → Create → Payment: only 100 remains → Submit.
   - Note box: in class this was done by adding the credit note as a second
     row in the Payment Entry's references. That works too, but Payment
     Reconciliation is the tool built for it and is easier to follow.
4. Deliver the 10 pens (SO → Delivery Note → Submit) to close the order.

## Exercises
- Sell Pencils to a new customer: invoice in two parts, pay in three.
- Return part of a delivery and refund the customer in cash instead of
  keeping a credit (Payment Entry type Pay against the credit note).

## Checkpoints
`T04a_C01_stock`, `T04a_C02_sales_order`, `T04a_C03_sales_invoice`, `T04a_C04_payment`,
`T04a_C05_delivery_note`, `T04a_C06_partial`, `T04a_C07_receivable`, `T04a_C08_return`

## What v16 actually does (found during capture)
- **Stock Balance** is a background report: click **Generate New Report**, wait.
- **Report View / Outstanding column** dropped; the Sales Invoice list (status) and
  Accounts Receivable cover "who owes us".
- Credit note made from the **original Sales Invoice** (Create → Return / Credit Note),
  Return Against set. On save/submit ERPNext shows a message about
  **Update Outstanding for Self** (ticked by default): the credit note keeps its own
  −100 balance and suggests Payment Reconciliation.
- **Payment Reconciliation**: tick only the new invoice + the credit note; with
  nothing/everything ticked the credit goes to the oldest invoice first.
- After the Sales Return the first Sales Order is **To Deliver** again (returned qty
  reduces delivered qty) → Status → **Close**.
- Empty grid row: tabbing out of the last item cell adds a blank row (script removes it).

## End state (verified)
Cash 44,600 Dr; Debtors 600 Dr (invoice of 600 unpaid); Stock In Hand 8,400 Dr;
SRBNB 250 Dr; Sales 3,200 Cr; COGS 1,350 Dr; Capital Stock 30,000 Cr; John 20,000 Cr;
Service 2,500 Cr; Office Rent 500 Dr.
Stock: Pen 365 (Stores), Pencil 950 (Stores), Pencil 50 (rejected, Finished Goods).
Open: SO2 has 25 pens to deliver; SO1 closed; SO3 completed.

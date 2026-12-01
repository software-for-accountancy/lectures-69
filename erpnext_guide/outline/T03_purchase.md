# Chapter 03 — Purchase (outline)

Source: `_transciptions/sa69_03_ERPNext - Purchase.en.txt`
Start snapshot: `T02_C08_cancel_amend_delete`  →  End snapshot: `T03_C08_partial_and_rejected` (= T04a START)

The transcript opens with cancel / amend / delete of a Journal Entry and the
"delete linked transactions" setting. That belongs to Chapter 02 (Accounting)
and is left out here.

## 0. The purchase cycle (diagram, no screenshot)
- Purchase Order → (financial path) Purchase Invoice → Payment Entry
- Purchase Order → (goods path) Purchase Receipt
- Only PI, Payment Entry and PR touch the ledgers; PO does not.
- Supplier Quotation exists before the PO but is skipped here.

## 1. Create a supplier (master data)
1. Buying workspace → Supplier → + Add Supplier
2. Supplier Name = "Pen Factory", Supplier Type = Company → Save
3. Open the supplier: point out the Connections dashboard and the
   Accounting tab (default payable account per supplier).

## 2. Create a Purchase Order
1. Buying → Purchase Order → + Add Purchase Order
2. Supplier = Pen Factory; Required By = today
3. Items table: Item Code → "+ Create a new Item" on the fly
   - Item Code "Pen", Item Group "Products" → Save
   - Note box: real item codes should be SKUs, not names.
4. Quantity 500, UOM Nos, Rate 10 → Amount 5,000
5. Scroll to totals → Save (Draft) → Submit
6. Print → PDF (what you send to the supplier). Mention Email needs mail setup.

## 3. Purchase Invoice (liability)
1. Buying → Purchase Invoice → + Add → Get Items From → Purchase Order
   (also show the shortcut: PO → Create → Purchase Invoice)
2. Check items/total → Save → Submit
3. Attach the supplier's original PDF (sidebar attachment)
4. View → Accounting Ledger:
   Dr Stock Received But Not Billed 5,000 / Cr Creditors 5,000
5. Chart of Accounts: both accounts sit under Liabilities.

## 4. Payment Entry (pay the supplier)
1. From the Purchase Invoice: Create → Payment
2. Mode of Payment = Cash; Paid Amount 5,000 pre-filled → Save → Submit
3. View → Accounting Ledger: Dr Creditors / Cr Cash
4. Note box: don't jump to Accounting → Payment Entry; use Create.

## 5. Purchase Receipt (goods arrive)
1. Back to the PO → Create → Purchase Receipt
2. Accepted Qty 500, Accepted Warehouse → Save → Submit
3. View → Stock Ledger (+500 Pen) and Accounting Ledger
   (Dr Stock In Hand / Cr Stock Received But Not Billed)
4. Chart of Accounts: SRBNB cleared, Stock Assets up 5,000.
5. Recap diagram: how value moves Cash → Creditors, SRBNB → Stock.

## 6. When things don't go perfectly: partial and rejected receipts
1. New PO: supplier "Pencil Factory" (created from the link field),
   item "Pencil" (Products), 1,000 × ฿5 → Submit
2. PO → Create → Purchase Invoice → Submit; → Create → Payment (Cash) → Submit
3. PO → Create → Purchase Receipt: Accepted Qty 900 → Submit
4. PO list: status "To Receive", % Received = 90 (List Settings)
5. PO → Create → Purchase Receipt again: remaining 100 pre-filled;
   Accepted 50, Rejected 50, Rejected Warehouse = Stores
   (must differ from Accepted Warehouse) → Submit
   - Warnbox: accepted + rejected must equal received (over-receipt error)
6. Accounting Ledger: rejected stock still valued as an asset, just in the
   rejected warehouse.

## Exercises (end of chapter)
- Run the full cycle again with a new supplier and item.
- Pay a supplier in two installments.

# Chapter 03 — Purchase (outline)

Source: `_transciptions/sa69_03_ERPNext - Purchase.en.txt`
Start snapshot: `T02_C08_cancel_amend_delete`  →  End snapshot: `T03_C10_return` (= T04a START)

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

## 6. When it isn't all at once (mirrors T04a §7)
1. New supplier Pencil Factory from the link field; PO 800 × 5 → submit.
2. **Update Items** on the submitted PO: 800 → 1,000.
3. Two supplier invoices: 600 (3,000) paid in full; 400 (2,000) pre-filled.
4. Pay the second in instalments: 1,000 now → **Partly Paid**.
5. Receive in parts: 900 (PO 90% received), then Buying Settings → untick
   **Bill for rejected quantity in Purchase Invoice** (default on; otherwise the
   receipt stays Partly Billed forever), then 50 accepted / 50 rejected.

## 7. Who do we still owe? (mirrors T04a §8)
- Purchase Invoice list; **Accounts Payable** shows the 1,000 open with ageing.

## 8. Returns and debit notes (mirrors T04a §9)
1. Receipt → Create → **Purchase Return** → prompt "Return Qty from Rejected
   Warehouse" → −50 from the rejected warehouse (value 0, no GL).
2. Second invoice → Create → **Return / Debit Note**, −50, untick
   **Update Outstanding for Self** → Dr Creditors 250 / Cr SRBNB 250;
   invoice outstanding 1,000 → 750.
   - Warnbox: a Debit Note made from the *return receipt* credits Cost of Goods
     Sold (zero-valued rejected goods) and leaves 250 stuck in SRBNB.
   - Notebox: three settlements — reduce unpaid invoice (here), refund
     (Payment type Receive), credit for next order (Payment Reconciliation, T04a).
3. PO back to To Receive → Status → **Close**. General Ledger on SRBNB = 0.

## Checkpoints
`T03_C01_supplier` … `T03_C07_chart_of_accounts`, `T03_C08_partial`,
`T03_C09_payable`, `T03_C10_return`

## End state (verified)
Cash 43,000 Dr; Stock In Hand 9,750 Dr; SRBNB 0; Creditors 750 Cr (second
pencil invoice open); Capital Stock 30,000 Cr; John 20,000 Cr; Service 2,500 Cr;
Office Rent 500 Dr. Stock: Pen 500, Pencil 950 (Stores).

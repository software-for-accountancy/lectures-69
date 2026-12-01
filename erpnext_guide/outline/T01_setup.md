# Chapter 01 — Setting up (outline)

Source: `_transciptions/sa69_02_ERPNext - Accounting Module.en.txt` (first ~15%)
Start snapshot: `T00_C01_fresh`  →  End snapshot: `T01_C06_user` (= T02 START)
Script: `erpnext_guide/capture/T01_setup.py` (captured on v16.61)

The class did this at the start of the accounting session. It is split out so
students secure and personalise their site before touching any data.
Paths below are the v16 UI, which differs from the class recording.

## 1. Finding your way around (no data changes)
1. After login (and at the site's bare address `/`) you see the **app chooser**:
   ERPNext, Frappe HR, Framework → click **ERPNext**.
   (Replaces the class's "website page → Apps → ERPNext".)
2. The desk: the **dock** on the far left lists modules (Setup, Accounts,
   Selling, Buying, Stock, Manufacturing, Projects, Assets, Quality); the
   **sidebar** shows the pages of the current module.
3. Click **Accounts** in the dock → the sidebar changes.
4. **Ctrl+K** (or the search icon in the dock) → type "Chart of Accounts" →
   **Open Chart of Accounts**. From here on the guide says "search for X".

## 2. Change your password
1. Avatar at the bottom of the dock → **My Settings** → **Change Password**.
2. Dialog: Set New Password; **Logout From All Devices** (untick to stay
   logged in here) → Change Password.
3. Test the new password in a private / incognito window.
   - Capture note: the script logs in as `ERP_USER` with `ERP_PASSWORD`;
     it sets the original password back at the end of the section. The
     guide text doesn't mention the revert.

## 3. Put your logo on the login page
1. Login page before: Frappe logo.
2. Search **Website Settings** → Home tab → Login Page → **App Logo** → Attach.
3. Upload dialog: **untick Private** (guests must be able to see it) → Upload → Save.
4. Login page in a private window shows the logo.
   - Note box: in v16 the login page always says "Sign In"; App Name is
     still in Website Settings but no longer shown, so the logo is what
     identifies the site.

## 4. Company
1. Setup (dock) → **Company** → IE CMU. Abbr, Default Currency, Country,
   Tax ID. Abbr is appended to account names (`Cash - IE`).
2. **Accounts** tab: the company's default accounts.
   - Note box: multi-company is supported; separate ledgers per company.

## 5. Fiscal year
1. Search **Fiscal Year**: `2026-2027`, 01-10-2026 → 30-09-2027 (Thai year).
   - Postings outside every fiscal year are refused; add the next year in time.
   - The script creates the year if the starting snapshot lacks it.

## 6. (Optional) Add a second user
1. Search **User** → Add User: `accountant@example.com`, First Name
   "Accountant", untick **Send Welcome Email** → Save.
2. Dialog **No Roles Specified** → **Add Roles** → tick Accounts Manager and
   Accounts User → Save.
3. **Password → Change Password** → set a first password.
   - Note box: roles are coarse; finer control via User Permissions.

## Exercises
- Change your password again and log in from another browser.
- Create a user that can only use the Selling module and check what they see.

## Checkpoints
`T01_C01_navigation`, `T01_C02_password`, `T01_C03_logo`, `T01_C04_company`,
`T01_C05_fiscal_year`, `T01_C06_user`

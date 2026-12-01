"""Chapter 01 — Setting up. Captures every screenshot used in
erpnext_latex/T01_setup/T01_setup.tex.

    uv run erpnext_guide/capture/T01_setup.py              # restore START, capture, checkpoint T01_C01..
    uv run erpnext_guide/capture/T01_setup.py --from 3     # restore T01_C02_*, run sections 3..end
    uv run erpnext_guide/capture/T01_setup.py --no-restore # capture on the current site state, save nothing
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from erpguide import BASE_URL, PASSWORD, USER, VIEWPORT, SCALE, Guide, Mark, run_chapter  # noqa: E402

TOPIC = 1
START = "T00_C01_fresh"  # freshly set-up site

ASSETS = Path(__file__).resolve().parents[1] / "assets"
NEW_PASSWORD = "Sfa@2569-demo"  # shown to the reader; reverted at the end of section 2
FISCAL_YEAR = "2026-2027"       # Thai fiscal year: 1 Oct 2026 – 30 Sep 2027


# ── small helpers specific to the v16 desk ───────────────────────────────────
def dock_item(g: Guide, title: str):
    return g.page.locator(f'.dock [title="{title}"]:visible, .dock [aria-label="{title}"]:visible').first


def menu_item(g: Guide, label: str):
    return g.page.locator("[role=menuitem]:visible, .dropdown-item:visible").filter(
        has_text=re.compile(rf"^\s*{re.escape(label)}\s*$")).first


def modal(g: Guide):
    return g.page.locator(".modal.show .modal-content").last




class fresh_browser:
    """A clean browser context, like an incognito window: no cookies, not logged in.

    While inside the block, g.page points at the new page so g.shot() works on it.
    """

    def __init__(self, g: Guide):
        self.g = g

    def __enter__(self):
        self.ctx = self.g.browser.new_context(viewport=VIEWPORT, device_scale_factor=SCALE, locale="en-US")
        self.saved = self.g.page
        self.g.page = self.ctx.new_page()
        return self.g.page

    def __exit__(self, *_):
        self.g.page = self.saved
        self.ctx.close()


# ── sections ─────────────────────────────────────────────────────────────────
def s1_navigation(g: Guide):
    g.goto("/app")
    tile = g.page.get_by_text("ERPNext", exact=True).first.locator("xpath=..")
    g.shot("apps-chooser", [Mark(tile, "1")], crop="full",
           title="App chooser", caption="After logging in you see the installed apps. Click \\textbf{ERPNext}. "
                   "(You land on the same page when you open the site's address without \\texttt{/app}.)")

    g.page.get_by_text("ERPNext", exact=True).first.click()
    g.settle(1200)
    g.shot("desk-home", [Mark(g.page.locator(".dock:visible").first, "1"),
                         Mark(g.page.locator(".body-sidebar:visible").first, "2")], crop="full",
           title="ERPNext desk: dock and sidebar", caption="The ERPNext desk. \\badge{1} The dock on the far left lists the modules "
                   "(Setup, Accounts, Selling, Buying, Stock \\ldots). \\badge{2} The sidebar shows "
                   "the pages of the module you are in.")

    acc = dock_item(g, "Accounts")
    acc.click()
    g.settle(1200)
    g.shot("desk-accounts", [Mark(acc, "1"), Mark(g.page.locator(".body-sidebar:visible").first, "2")],
           crop="full",
           title="Accounts module", caption="Click a module in the dock, e.g.\\ \\textbf{Accounts}, and the sidebar changes to that module's pages.")

    g.page.keyboard.press("Control+k")
    g.page.wait_for_timeout(600)
    g.page.keyboard.type("Chart of Accounts", delay=30)
    g.page.wait_for_timeout(1200)
    box = g.page.locator(".modal.show .awesomebar-input-row").first
    hit = g.page.locator(".modal.show [role=option]:visible, .modal.show li:visible").filter(
        has_text=re.compile(r"^\s*Open Chart of Accounts\s*$")).first
    g.shot("search", [Mark(box, "1"), Mark(hit, "2")], crop="full",
           title="Search (Ctrl+K)", caption="Press \\textbf{Ctrl+K} (or click the search icon in the dock) and type what you are "
                   "looking for. Pick \\textbf{Open Chart of Accounts} to jump straight there.")
    hit.click()
    g.settle(1500)
    g.shot("search-result", [], crop="full",
           title="Chart of Accounts opened from search", caption="The search took you directly to the Chart of Accounts. The guide often says "
                   "``search for \\ldots'' --- this is what it means.")


def s2_password(g: Guide):
    g.goto("/desk/setup/home")
    um = dock_item(g, "User Menu")
    um.click()
    g.page.wait_for_timeout(500)
    ms = menu_item(g, "My Settings")
    g.shot("user-menu", [Mark(um, "1"), Mark(ms, "2")], crop="full",
           title="User menu", caption="Click your avatar at the bottom of the dock and choose \\textbf{My Settings}.")
    ms.click()
    g.settle(1200)
    btn = g.page.locator(".modal.show .change-password-btn:visible").first
    g.shot("my-settings", [Mark(btn, "1")], crop=modal(g),
           title="My Settings", caption="My Settings opens on your profile. Click \\textbf{Change Password}.")
    btn.click()
    g.settle(800)
    g.set_value("new_password", NEW_PASSWORD)
    g.set_check("logout_all_sessions", False)
    go = g.button("Change Password")
    g.shot("change-password", [Mark(g.field("new_password"), "1"),
                               Mark(g.field("logout_all_sessions"), "2"), Mark(go, "3")], crop=modal(g),
           title="Change Password dialog", caption="Type the new password. \\badge{2} Leave \\textbf{Logout From All Devices} unticked "
                   "if you want to stay logged in here. Then click \\textbf{Change Password}.")
    go.click()
    g.settle(1200)
    g.page.keyboard.press("Escape")
    g.settle()

    # Try the new password in a clean browser (like an incognito window).
    with fresh_browser(g) as p:
        p.goto(f"{BASE_URL}/login")
        p.wait_for_timeout(1500)
        p.locator("#login_email").fill(USER)
        p.locator("#login_password").fill(NEW_PASSWORD)
        cont = p.get_by_role("button", name="Continue").first
        g.shot("login-new-password", [Mark(p.locator("#login_password"), "1"), Mark(cont, "2")],
               crop=p.locator(".page-card, .login-content, form").first,
               title="Testing the new password", caption="Test the new password in a private (incognito) window, so you don't have to log out "
                       "of your main window.")
        cont.click()
        p.wait_for_url(re.compile(r"/(app|desk)"), timeout=20000)
        p.wait_for_timeout(1500)
        g.shot("login-success", [], crop="full",
               title="Logged in", caption="Logged in with the new password.")

    # Put the old password back so later chapters (and the capture scripts) still log in.
    g.js("""pw => frappe.call({method: 'frappe.core.doctype.user.user.change_password',
                              args: {user: frappe.session.user, new_password: pw, logout_all_sessions: 0}})""",
         PASSWORD)
    r = g.ctx.request.post(f"{BASE_URL}/api/method/login", data={"usr": USER, "pwd": PASSWORD})
    assert r.ok, "could not restore the original password"


def s3_logo(g: Guide):
    with fresh_browser(g) as p:
        p.goto(f"{BASE_URL}/login")
        p.wait_for_timeout(1500)
        g.shot("login-before", [Mark(p.locator("img.app-logo").first, "1")],
               crop=p.locator(".page-card, .login-content, form").first,
               title="Default login page", caption="The default login page shows the Frappe logo, the same on every site.")

    g.goto("/app/website-settings")
    logo = g.field("app_logo")
    g.shot("website-settings", [Mark(logo, "1")],
           title="Website Settings", caption="Search for \\textbf{Website Settings}. In the \\textbf{Login Page} section, "
                   "click \\textbf{Attach} under \\textbf{App Logo}.")
    logo.locator("button:visible").first.click()
    g.settle(800)
    g.page.locator(".modal.show input[type=file]").first.set_input_files(str(ASSETS / "company-logo.png"))
    g.page.wait_for_timeout(800)
    priv = g.page.locator(".modal.show label:visible").filter(has_text=re.compile(r"^\s*Private\s*$")).first
    box = priv.locator("input[type=checkbox]").first
    if box.is_checked():
        box.click()
    up = g.button("Upload")
    g.shot("logo-upload", [Mark(priv, "1"), Mark(up, "2")], crop=modal(g),
           title="Uploading the logo", caption="Choose your logo image (PNG, square works best). \\badge{1} Untick \\textbf{Private}: "
                   "the login page is seen by people who are not logged in, so the logo must be public. "
                   "Then click \\textbf{Upload}.")
    up.click()
    g.settle(1500)
    g.save()
    g.shot("website-settings-saved", [Mark(g.field("app_logo"), "1")],
           title="Logo attached", caption="The logo is attached. Save the settings (\\textbf{Ctrl+S}).")

    with fresh_browser(g) as p:
        p.goto(f"{BASE_URL}/login")
        p.wait_for_timeout(1500)
        g.shot("login-after", [Mark(p.locator("img.app-logo").first, "1")],
               crop=p.locator(".page-card, .login-content, form").first,
               title="Login page with your logo", caption="Open the login page in a private window: your logo now identifies your site.")


def s4_company(g: Guide):
    g.goto("/desk/setup/home")
    item = g.sidebar("Company")
    g.shot("setup-company-link", [Mark(dock_item(g, "Setup"), "1"), Mark(item, "2")], crop="full",
           title="Opening the company", caption="\\textbf{Setup} $\\rightarrow$ \\textbf{Company}.")
    item.click()
    g.settle(1200)
    if g.js("() => !window.cur_frm"):  # list view → open the only company
        g.page.locator(".list-row:visible a.list-subject, .list-row:visible .list-subject a").first.click()
        g.settle(1200)
    g.top()
    g.shot("company-details", [Mark(g.field("abbr"), "1"), Mark(g.field("default_currency"), "2"),
                               Mark(g.field("country"), "3"), Mark(g.field("tax_id"), "4")],
           title="Company details", caption="The company created when the site was set up. \\badge{1} The abbreviation is added "
                   "to account names (e.g.\\ \\texttt{Cash - IE}). \\badge{4} Fill in your Tax ID for printed "
                   "documents. Every document and every ledger entry belongs to a company.")
    g.open_tab("Accounts")
    g.shot("company-accounts", [Mark(g.tab("Accounts"), "1")],
           title="Company default accounts", caption="The \\textbf{Accounts} tab holds the company's default accounts "
                   "(receivable, payable, cash, round off \\ldots) that documents use automatically.")


def s5_fiscal_year(g: Guide):
    exists = g.ctx.request.get(f"{BASE_URL}/api/resource/Fiscal Year/{FISCAL_YEAR}").ok
    if not exists:
        g.goto("/app/fiscal-year/new")
        g.set_value("year", FISCAL_YEAR)
        g.set_value("year_start_date", "01-10-2026")
        g.set_value("year_end_date", "30-09-2027")
        g.shot("fiscal-year-new", [Mark(g.field("year"), "1"), Mark(g.field("year_start_date"), "2"),
                                   Mark(g.field("year_end_date"), "3")],
               caption="Create the fiscal year that contains today's date.")
        g.save()
    g.goto("/app/fiscal-year")
    row = g.page.locator(".list-row-container:visible, .list-row:visible").filter(has_text=FISCAL_YEAR).first
    g.shot("fiscal-year-list", [Mark(row, "1")],
           title="Fiscal Year list", caption="Search for \\textbf{Fiscal Year}. Postings are only allowed on dates inside a fiscal year.")
    g.goto(f"/app/fiscal-year/{FISCAL_YEAR}")
    g.shot("fiscal-year", [Mark(g.field("year_start_date"), "1"), Mark(g.field("year_end_date"), "2")],
           title="Fiscal year 2026-2027", caption="The Thai fiscal year runs from 1 October to 30 September.")


def s6_user(g: Guide):
    g.goto("/app/user")
    g.shot("user-list", [Mark(g.primary(), "1")],
           title="User list", caption="Search for \\textbf{User} and click \\textbf{Add User}.")
    g.goto("/app/user/new")
    g.set_value("email", "accountant@example.com")
    g.set_value("first_name", "Accountant")
    g.set_check("send_welcome_email", False)
    g.shot("user-new", [Mark(g.field("email"), "1"), Mark(g.field("first_name"), "2"),
                        Mark(g.field("send_welcome_email"), "3")],
           title="New user", caption="Enter the email and first name. Untick \\textbf{Send Welcome Email} "
                   "(the class site has no email server) and save.")
    g.save()

    add = g.page.locator(".modal.show button:visible").filter(has_text=re.compile(r"^\s*Add Roles\s*$")).first
    add.wait_for()
    g.shot("user-no-roles", [Mark(add, "1")], crop=modal(g),
           title="No Roles Specified", caption="A user without roles can't do anything, so ERPNext asks you to add some. Click \\textbf{Add Roles}.")
    add.click()
    g.settle(800)
    if not g.page.locator(".tab-pane.active[id$=roles_permissions_tab]").count():
        g.open_tab("Roles & Permissions")
    picks = []
    for role in ["Accounts Manager", "Accounts User"]:
        lab = g.page.locator(".tab-pane.active label:visible").filter(
            has_text=re.compile(rf"^\s*{re.escape(role)}\s*$")).first
        box = lab.locator("input[type=checkbox]").first
        if not box.is_checked():
            box.click()
        picks.append(lab)
    g.settle()
    g.shot("user-roles", [Mark(g.tab("Roles & Permissions"), "1")] +
           [Mark(l, str(i)) for i, l in enumerate(picks, 2)],
           title="Assigning roles", caption="On \\textbf{Roles \\& Permissions}, tick the roles this person needs "
                   "--- here \\textbf{Accounts Manager} and \\textbf{Accounts User}.")
    g.save()

    g.top()
    btn = g.open_group("Password")
    item = g.group_item("Change Password")
    g.shot("user-password-menu", [Mark(btn, "1"), Mark(item, "2")],
           title="Password menu", caption="Give the new user a first password: \\textbf{Password} $\\rightarrow$ \\textbf{Change Password}.")
    item.click()
    g.settle(800)
    g.set_value("new_password", "Acc@2569-demo")
    go = g.button("Change Password")
    g.shot("user-set-password", [Mark(g.field("new_password"), "1"), Mark(go, "2")], crop=modal(g),
           title="Setting the user's password", caption="The same dialog as for your own password. Tell the person their password; "
                   "they can change it later under My Settings.")
    go.click()
    g.settle(1200)


SECTIONS = [s1_navigation, s2_password, s3_logo, s4_company, s5_fiscal_year, s6_user]

if __name__ == "__main__":
    run_chapter(TOPIC, "T01_setup", START, SECTIONS, sys.argv[1:])

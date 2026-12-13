# Green Expense

Simple, native-style **Expense management** for **ERPNext v15 and v16**, by Green Digitize.

## What it does

- **Expenses** workspace in the left sidebar, with its own icon. It has a line chart (Expense Trend), number cards, Quick Access shortcuts and Reports & Masters cards, laid out like ERPNext's native Selling and Buying workspaces.
- **Expense Entry** (auto number `EXP-YYYY-#####`) holds 1 to 100+ lines. Each line needs an **Expense Head**; the **Vendor** is mandatory too.
- **Expense Vendor** is a separate vendor list (it does not mix with ERPNext *Supplier*). A **Miscellaneous** vendor is created on install.
- **Expense Head** is linked to an **Expense ledger in the Chart of Accounts**. When you leave the account empty, it is created automatically (under *Indirect Expenses*, or under any Expense group you pick).
- **Tax / no tax** works for any country: pick a native *Purchase Taxes and Charges Template* or add rows yourself (rate % or fixed amount). Each row can be *Add* (VAT/GST input) or *Deduct* (withholding), and *Amounts are Tax Inclusive* is supported.
- **Bill / Receipt No** and **Bill Date** let you search and filter by the vendor's bill number, and a duplicate bill number shows a warning.
- **Added By** (user) and **Paid From** (Cash/Bank account) record who added the expense and which account paid it.
- On **Submit**, a native **Journal Entry** (Cash Entry or Bank Entry) is posted: Dr expense ledgers and taxes, Cr cash/bank. Cancelling the expense cancels that Journal Entry.
- **Search** works by vendor, bill no, expense head, added by, paid from and date (list filters, global search, reports).
- **Reports**: *Expense Register* (line-wise) and *Expense Summary* (group by Head, Vendor, Account, Paid From, Added By, Cost Center or Month, with a chart).

## v1.1 additions

- **Expense Settings** (Expenses > Expense Settings) can be changed only by System Manager / Accounts Manager:
  - The **Bill / Receipt photo** can be made mandatory before Submit (optional), for every expense or only above an amount.
  - **Approval** can be required above a limit (default 5,000). The approver role (default Accounts Manager) gets *Approve / Reject* buttons, and an approver's own entries are approved when they submit them.
  - **Monthly budget** check works per Expense Head: *Warn* or *Stop*.
- **Expense Head > Monthly Budget**: the form shows this month's spent amount and balance.
- **Cheque / Reference No + Date** fields appear when paying from a Bank account (mandatory there) and are copied to the Journal Entry.
- **Expense Voucher** print format (green style, amount in words, Prepared / Approved / Received By) is the default print.
- List view shows *Pending Approval / Approved / Rejected*, and the workspace has a *Pending Approval* shortcut.

## Install (zip)

```bash
cd ~/frappe-bench
unzip -o ~/green_expense.zip -d apps/
./env/bin/pip install -e apps/green_expense
sed -i -e '$a\' sites/apps.txt && (grep -qx green_expense sites/apps.txt || echo green_expense >> sites/apps.txt)
bench --site YOUR_SITE install-app green_expense
bench build --app green_expense
bench --site YOUR_SITE clear-cache
bench restart        # production (supervisor) only
```

Then reload the browser with **Ctrl+Shift+R**.

## Update to a new version

```bash
cd ~/frappe-bench
rm -rf apps/green_expense && unzip -o ~/green_expense.zip -d apps/
bench --site YOUR_SITE migrate
bench build --app green_expense
bench restart
```

## Permissions

The app uses the native roles: **Accounts User** (create, submit, cancel), **Accounts Manager** and **System Manager** (full).

## License

MIT, Green Digitize (greendigitize@gmail.com)

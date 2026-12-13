# Green Expense

Simple, native-style **Expense management** for **ERPNext v15 and v16**, by Green Digitize.

Record any business expense directly: rent, utilities, fuel, bank charges and so on. Each expense has a vendor, a bill number, an expense head and tax, and posts to the books automatically. The app is for the admin or an authorized person and works alongside HRMS (Employee Expense Claims), whether HRMS is installed before or after it.

## Features

- **Green Expenses workspace** in the left sidebar, with its own icon: an Expense Trend line chart, number cards (This Month, This Year, Drafts), Quick Access shortcuts and Reports & Masters, laid out like ERPNext's native workspaces. The page updates itself after every save, submit or cancel.
- **Expense Entry** (auto number `EXP-YYYY-#####`) holds one line or hundreds.
  - **Vendor** and an **Expense Head** on every line are mandatory.
  - **Bill / Receipt No** and **Bill Date** are searchable, and a duplicate bill number gives a warning.
  - **Added By** records the user; **Paid From** records the Cash or Bank account.
  - **Cheque / Reference No + Date** are required when paying from a Bank account.
- **Expense Vendor** is a separate, searchable vendor list that does not mix with ERPNext *Supplier*. A **Miscellaneous** vendor is ready on install.
- **Expense Head** is linked to an Expense ledger in the **Chart of Accounts**. If you leave the account empty, it is created automatically under *Indirect Expenses* (or under any Expense group you choose). An optional **Monthly Budget** shows the amount spent this month and the balance.
- **Tax for any country**: use a native *Purchase Taxes and Charges Template* or add rows yourself, with rate % or fixed amount, *Add* (VAT/GST) or *Deduct* (withholding), and tax-inclusive amounts.
- **Accounting**: on Submit, a native **Journal Entry** (Cash or Bank Entry) is posted: Dr expense and tax accounts, Cr cash/bank. Cancelling the expense cancels the Journal Entry.
- **Expense Settings** (System Manager / Accounts Manager only):
  - Bill / receipt photo mandatory before Submit (optional, for all expenses or above an amount)
  - Approval above a limit, by an approver role (Approve / Reject, with notification)
  - Monthly budget check: *Warn* or *Stop*
- **Expense Voucher** print format: green style, amount in words, Prepared / Approved / Received By.
- **Reports**: *Expense Register* (line-wise) and *Expense Summary* (group by Head, Vendor, Account, Paid From, Added By, Cost Center or Month, with a chart).

## Installation

```bash
cd ~/frappe-bench
bench get-app https://github.com/greendigitize/green_expense.git --branch main
bench --site your-site.com install-app green_expense
bench build --app green_expense
bench --site your-site.com clear-cache
bench restart
```

Replace `your-site.com` with your site name (`ls sites` shows it). Then reload the browser with **Ctrl+Shift+R**.

## Update

```bash
cd ~/frappe-bench/apps/green_expense
git pull
cd ~/frappe-bench
bench --site your-site.com migrate
bench build --app green_expense
bench restart
```

## Requirements

- ERPNext v15 or v16
- HRMS is optional; Green Expense works with or without it

## Permissions

Green Expense uses ERPNext's own roles:

- **Accounts User** can create, submit and cancel expenses.
- **Accounts Manager** and **System Manager** have full access and can change Expense Settings.

## License

MIT, Green Digitize (greendigitize@gmail.com)

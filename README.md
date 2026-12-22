<div align="center">

# Green Expense

**Simple, native-style Expense Management for ERPNext v15 & v16**

[![License: MIT](https://img.shields.io/badge/License-MIT-2E9E5B.svg)](license.txt)
[![ERPNext](https://img.shields.io/badge/ERPNext-v15%20%7C%20v16-0089FF.svg)](https://github.com/frappe/erpnext)
[![Frappe](https://img.shields.io/badge/Frappe-Framework-171717.svg)](https://github.com/frappe/frappe)
[![Works with HRMS](https://img.shields.io/badge/HRMS-compatible-6E56CF.svg)](https://github.com/frappe/hrms)
[![Any Country Tax](https://img.shields.io/badge/Tax-any%20country-C9A227.svg)](#-features)
[![Free Forever](https://img.shields.io/badge/Free-Forever-2E9E5B.svg)](#-license)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/greendigitize/green_expense/pulls)
[![Made in Pakistan](https://img.shields.io/badge/Made%20in-Pakistan-01411C.svg)](#)

</div>
<div>
<p align="center">
  <img src="./assets/green-digitize-banner.svg" width="100%">
</p>
</div>

---

Record every business expense in seconds (rent, utilities, fuel, bank charges and more) with a vendor, a bill number, an expense head and tax. Each expense **posts to your books automatically**.

Green Expense is built for the **admin or an authorized person** who pays expenses directly. It sits next to HRMS *Employee Expense Claims* without any conflict, whether HRMS is installed before or after it.

## ✨ Features

### 📊 Expenses workspace
- The **Expenses** entry in the left sidebar has its own icon and fits in like a native ERPNext module.
- It has an **Expense Trend** line chart and number cards (*This Month*, *This Year*, *Drafts*).
- **Quick Access** shortcuts (Add Expense, Drafts, Pending Approval…) and a **Reports & Masters** card.
- The page **updates itself** after every save, submit or cancel, so you never need to press F5.

### 🧾 Expense Entry
- Auto numbering `EXP-YYYY-#####`. One entry can hold one line or hundreds.
- **Vendor** and an **Expense Head** on every line are mandatory.
- **Bill / Receipt No** and **Bill Date** are searchable, and a duplicate bill number gives a warning.
- **Added By** records the user; **Paid From** records the Cash or Bank account.
- **Cheque / Reference No + Date** are required when paying from a Bank account.

### 🗂️ Expense Heads linked to the Chart of Accounts
- Every ledger under **Indirect Expenses** appears in the Expense Head list **automatically**, for every company.
- A new account added in the Chart of Accounts shows up as an Expense Head at once.
- A new Expense Head creates its own ledger in the Chart of Accounts.
- One ledger can have only one Expense Head, so the same expense is never booked under two heads.
- An optional **Monthly Budget** per head shows the amount spent this month and the balance left.

### 🏪 Expense Vendors
- A separate, searchable vendor list that **does not mix with ERPNext Supplier**.
- A **Miscellaneous** vendor is ready on install.

### 💰 Tax for any country
- Use a native **Purchase Taxes and Charges Template** or add tax rows yourself.
- Each row can be a rate % or a fixed amount.
- **Add** (VAT / GST) or **Deduct** (withholding).
- Tax-inclusive amounts are supported (for example a receipt total).

### 📒 Accounting
- On **Submit**, a native **Journal Entry** (Cash or Bank Entry) is posted: Dr expense and tax accounts, Cr cash / bank.
- **Cancel** the expense and its Journal Entry is cancelled too.

### ⚙️ Expense Settings (System Manager / Accounts Manager only)
- **Bill / receipt photo** mandatory before Submit: optional, for all expenses or only above an amount.
- **Approval** above a limit by an approver role, with Approve / Reject and a notification to the user.
- **Monthly budget** check: *Warn* or *Stop*.

### 🖨️ Print & Reports
- **Expense Voucher** print format: green style, amount in words, *Prepared / Approved / Received By*.
- **Expense Register**: line-wise, filter by vendor, head, bill no, paid from, added by and date.
- **Expense Summary**: group by Head, Vendor, Account, Paid From, Added By, Cost Center or Month, with a chart.

## 🌟 Why Green Expense?

| | |
|---|---|
| ✅ **Native ERPNext** | Uses ERPNext's own accounts, Journal Entry, tax templates and roles. Nothing native is changed. |
| ✅ **No double entries** | Expense Heads come from your Chart of Accounts, so there is one ledger per expense. |
| ✅ **Fast** | One screen, any number of lines, tax included. |
| ✅ **Controlled** | Approval limits, monthly budgets and bill photos, all switched on or off by the admin. |
| ✅ **Searchable** | Find any expense by vendor, bill number, head, user or date. |
| ✅ **Safe with HRMS** | No name clash with HRMS on v15 or v16. |

## 📦 Installation

```bash
cd ~/frappe-bench
bench get-app https://github.com/greendigitize/green_expense.git
bench --site your-site.com install-app green_expense
bench build --app green_expense
bench --site your-site.com clear-cache
bench restart
```

Replace `your-site.com` with your site name (`ls sites` shows it), then reload the browser with **Ctrl+Shift+R**.

## 🧩 Requirements

- ERPNext **v15** or **v16**
- HRMS is optional; Green Expense works with or without it

## 🔐 Permissions

Green Expense uses ERPNext's own roles:

- **Accounts User** can create, submit and cancel expenses.
- **Accounts Manager** and **System Manager** have full access and can change Expense Settings.

## 🖨️ PDF and Multi-Site Note

ERPNext makes PDFs by opening the site from the server itself. If your site name exists only in your PC's hosts file (for example `frappe.com`), add it on the Linux server once:

```bash
echo "127.0.0.1 your-site.com" | sudo tee -a /etc/hosts
```

On your Windows PC, the hosts file should point the site name to the server's IP.

## 📬 Contact

**HAFIZ SAQIB**, Green Digitize
📧 [greendigitize@gmail.com](mailto:greendigitize@gmail.com)

Found a bug or have an idea? Open an [Issue](https://github.com/greendigitize/green_expense/issues) or send an email.

## 📄 License

MIT. Free to use, change and share.

---

<div align="center">

**Made with 💝 from Pakistan**

</div>

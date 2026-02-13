# HR Annual Leave Encashment

This Odoo 18 module extends the HR Time Off application to manage the conversion of unused leave days into monetary compensation. It supports both manual requests and automatic year-end encashment, with seamless integration into Odoo Payroll.

## 🚀 Key Features

- **Encashment Workflow**: Dedicated model for leave encashment requests with a multi-stage approval process (**Draft** -> **Approved** -> **Paid**).
- **Auto-Deduction**: Automatically reduces the employee's leave balance upon encashment approval.
- **Dynamic Calculation**: Encashment amounts are calculated using a dynamic daily wage divisor based on the employee's **Resource Calendar** (Working Days) instead of a fixed 30-day month.
- **Year-End Automation**: A scheduled action (Cron) can automatically convert unused leaves for specific leave types at the end of the year.
- **Payroll Integration**: Automatically adds encashment amounts as "Other Inputs" in payslips, governed by the `ENCASHMENT` salary rule.
- **Analysis Views**: Includes Pivot and Graph views for tracking encashment trends across the organization.

## 🛠 Installation

1. Ensure you have `hr_holidays` and `hr_payroll` modules installed.
2. Copy the `hr_quarterly_leave_encashment` folder to your custom addons directory.
3. Update the Apps list and search for "HR Annual Leave Encashment".
4. Click **Install**.

## 📖 User Manual

### 1. Configuration
- **Leave Types**: To enable automatic year-end encashment, go to **Time Off** -> **Configuration** -> **Leave Types**. Open a leave type and check the **Auto Encash at Year End** box.
- **Salary Structure**: Ensure the `ENCASHMENT` salary rule is added to your employees' salary structures (defaulted to `Regular Pay`).

### 2. Manual Encashment Request
- **Create**: Employees or HR Officers can go to **Time Off** -> **My Time Off** -> **Encashments** and create a new request.
- **Calculate**: The system will fetch the contract wage and use the working days of the current month (from the employee's calendar) to calculate the daily rate.
- **Approve**: An HR Manager must click **Approve** to validate the request. This will immediately deduct the days from the employee's time off balance.

### 3. Automatic Encashment
- The system runs a scheduled action on **December 31st** (configurable in Technical -> Scheduled Actions) to find all employees with remaining balances in "Auto Encash" enabled leave types.
- It creates and approves encashment records for the remaining balance.

### 4. Payroll Processing
- When computing a payslip, the system checks for any **Approved** but **Unpaid** encashment records for the employee.
- The total amount is added to the payslip under the **Other Inputs** tab with the code `LEAVE_ENCASHMENT`.
- When the payslip is set to **Done**, the linked encashment records are automatically marked as **Paid**.

## ⚖️ License
Licensed under LGPL-3.
Developed by **TopTech Solutions PLC**.

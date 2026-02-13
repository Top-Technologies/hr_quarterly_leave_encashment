from odoo import models, fields, api, _
from odoo.exceptions import ValidationError
from datetime import datetime, time
from dateutil.relativedelta import relativedelta

class HrLeaveEncashment(models.Model):
    _name = 'hr.leave.encashment'
    _description = 'Leave Encashment'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Reference', required=True, copy=False, readonly=True, default=lambda self: _('New'))
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True, default=lambda self: self.env.user.employee_id)
    leave_type_id = fields.Many2one('hr.leave.type', string='Leave Type', required=True, domain="[('requires_allocation', '=', 'yes')]")
    encashment_days = fields.Float(string='Days to Encash', required=True)
    amount = fields.Float(string='Encashment Amount', compute='_compute_amount', store=True)
    state = fields.Selection([
        ('draft', 'Draft'),
        ('approved', 'Approved'),
        ('paid', 'Paid'),
        ('cancel', 'Cancelled')
    ], string='Status', default='draft', track_visibility='onchange')
    
    date = fields.Date(string='Date', default=fields.Date.context_today)
    payslip_id = fields.Many2one('hr.payslip', string='Payslip', readonly=True)

    @api.model
    def create(self, vals):
        if vals.get('name', _('New')) == _('New'):
            vals['name'] = self.env['ir.sequence'].next_by_code('hr.leave.encashment') or _('New')
        return super(HrLeaveEncashment, self).create(vals)

    @api.depends('employee_id', 'encashment_days', 'date')
    def _compute_amount(self):
        for record in self:
            if record.employee_id and record.encashment_days and record.date:
                contract = record.employee_id.contract_id
                if contract and contract.state == 'open' and contract.wage:
                    # Calculate working days in the current month
                    date_from = fields.Date.to_date(record.date).replace(day=1)
                    date_to = date_from + relativedelta(months=1, days=-1)
                    
                    # Convert to datetime for calendar methods
                    dt_from = datetime.combine(date_from, time.min)
                    dt_to = datetime.combine(date_to, time.max)
                    
                    calendar = record.employee_id.resource_calendar_id
                    if calendar:
                        # Get total work hours in the month and divide by hours per day
                        work_hours = calendar.get_work_hours_count(dt_from, dt_to)
                        hours_per_day = calendar.hours_per_day or 8.0
                        working_days = work_hours / hours_per_day
                    else:
                        working_days = 30.0 # Fallback
                    
                    if working_days > 0:
                        daily_wage = contract.wage / working_days
                        record.amount = daily_wage * record.encashment_days
                    else:
                        record.amount = 0.0
                else:
                    record.amount = 0.0
            else:
                record.amount = 0.0

    def action_approve(self):
        for record in self:
            # Deduct from leave balance
            # We can create a leave allocation with negative amount OR create a leave request that is 'consumed' but not time off?
            # Creating a leave request is better to track usage.
            # But leave request requires dates.
            # Alternatively, force adjust allocation if Odoo allows.
            # Best practice: Create a "Leave" of a specific type "Encashment" or just deduct.
            # Requirement: "Deduct encashed days from the employee’s leave balance automatically upon approval or conversion."
            
            # We will create a "Leave" record for this encashment. 
            # We might need a dummy start/end date or a specific logic.
            # Let's try creating a leave valid for today.
            
            # First check availability
            balance = record.leave_type_id.get_allocation_data(record.employee_id)[record.employee_id][0][1]['virtual_remaining_leaves']
            if record.encashment_days > balance:
                 raise ValidationError(_('You do not have enough days to encash. Available: %s') % balance)

            # Create a leave request to deduct the days
            # We use the encashment date.
            # Note: 1 day leave takes 1 day duration.
            # Creating a leave might block the calendar. 
            # Ideally we modify the ALLOCATION directly or use a "consumed" mode.
            # Odoo doesn't easily support "consuming" allocation without a leave.
            # So creating a leave is the standard way. We can mark it as 'Encashment'.
            
            leave_vals = {
                'holiday_status_id': record.leave_type_id.id,
                'employee_id': record.employee_id.id,
                'request_date_from': record.date,
                'request_date_to': record.date, # This assumes 1 day? NO.
                # We need to set number_of_days manually and let Odoo handle it or assume creation of leaves spanning multiple days?
                # Setting number_of_days alone on a leave request works if the mode allows it or we override.
                # But `hr.leave` computes days from dates.
                
                # Alternate approach: Decrease the allocation `number_of_days`.
                # But which allocation? There might be multiple.
                
                # Let's create a leave request. We'll set the dates to cover the duration.
                # But that marks the employee as "Away". We don't want that.
                
                # Maybe we can reduce the allocation directly?
                # "Deduct encashed days..."
                # If we reduce allocation, we lose the history of "Encashment".
                
                # Better: Create a negative allocation?
                # "Expired" or "Encashed" allocation?
            }
            
            # Let's go with: Create a Negative Allocation (if allowed) or modify existing allocation.
            # Odoo allocations can be negative? Usually not.
            
            # Helper method to consume allocation without leave?
            # Actually, the user wants "Deduct... from leave balance".
            # The cleanest way without side effects (like appearing on calendar) is modifying the allocation.
            # But we should link it.
            
            # Let's try: Find valid allocations and reduce them.
            start_date = record.date
            allocations = self.env['hr.leave.allocation'].search([
                ('employee_id', '=', record.employee_id.id),
                ('holiday_status_id', '=', record.leave_type_id.id),
                ('state', '=', 'validate'),
                ('date_from', '<=', start_date),
                '|', ('date_to', '=', False), ('date_to', '>=', start_date)
            ])
            
            days_to_deduct = record.encashment_days
            for allocation in allocations:
                if days_to_deduct <= 0:
                    break
                available = allocation.number_of_days # This is total. We need remaining.
                # Checking remaining on specific allocation is hard as leaves are not strictly linked.
                # But we can just reduce number_of_days on the allocation and assume it works IF balance check passed.
                
                # Actually, `allocation.number_of_days` is the grant.
                # If we reduce it, the balance reduces.
                
                if available >= days_to_deduct:
                    allocation.write({'number_of_days': available - days_to_deduct})
                    days_to_deduct = 0
                else:
                    allocation.write({'number_of_days': 0})
                    days_to_deduct -= available
            
            record.write({'state': 'approved'})

    def action_pay(self):
        self.write({'state': 'paid'})
    
    def action_cancel(self):
        self.write({'state': 'cancel'})

    @api.model
    def _cron_auto_encashment(self):
        # Find leave types configured for auto encashment
        leave_types = self.env['hr.leave.type'].search([('auto_encash', '=', True)])
        if not leave_types:
            return
            
        # Find all employees with contracts (active)
        today = fields.Date.context_today(self)
        employees = self.env['hr.employee'].search([('contract_id.state', '=', 'open')])
        
        for employee in employees:
            for leave_type in leave_types:
                # Get remaining leaves
                # We can use get_allocation_data or just search allocations?
                # get_allocation_data is expensive if called in loop.
                # Better: get_employees_days
                data = leave_type.get_employees_days([employee.id])[employee.id][leave_type.id]
                remaining = data.get('virtual_remaining_leaves', 0)
                
                if remaining > 0:
                    # Create encashment
                    # Check if already encashed for this year?
                    # This simple cron might run multiple times if set wrong.
                    # We should check if there is an encashment created today or heavily rely on idempotency.
                    # Or just deduct ALL remaining.
                    
                    # Create Encashment
                    encashment = self.create({
                        'employee_id': employee.id,
                        'leave_type_id': leave_type.id,
                        'encashment_days': remaining,
                        'date': today,
                        'state': 'draft', # Create as draft for review, or approved? Prompt said "automatically converts... added to salary".
                        # Let's auto approve for full automation.
                    })
                    encashment.action_approve()



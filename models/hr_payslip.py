from odoo import models, fields, api, _

class HrPayslip(models.Model):
    _inherit = 'hr.payslip'

    def compute_sheet(self):
        for payslip in self:
            # 1. Gather Encashments
            # Find encashments that are approved and belonging to this employee
            # And either not paid (state='approved') and not linked to another payslip
            # OR linked to THIS payslip (for re-computation)
            
            encashments = self.env['hr.leave.encashment'].search([
                ('employee_id', '=', payslip.employee_id.id),
                ('state', '=', 'approved'),
                '|', ('payslip_id', '=', False), ('payslip_id', '=', payslip.id)
            ])
            
            total_amount = sum(encashments.mapped('amount'))
            
            # 2. Add/Update Input Line
            if total_amount > 0:
                input_type = self.env.ref('hr_quarterly_leave_encashment.input_type_leave_encashment', raise_if_not_found=False)
                if input_type:
                    # Check if input line exists
                    input_line = payslip.input_line_ids.filtered(lambda l: l.input_type_id == input_type)
                    if input_line:
                        input_line.amount = total_amount
                    else:
                        payslip.write({'input_line_ids': [(0, 0, {
                            'input_type_id': input_type.id,
                            'amount': total_amount,
                            'name': 'Leave Encashment'
                        })]})
                    
                    # Link encashments to this payslip to prevent double payment
                    encashments.write({'payslip_id': payslip.id})
            
            # If total_amount is 0, we should maybe remove the input line if it exists?
            # Or assume manual adjustment allowed. We leave it alone if it's 0 but verify.
            
        return super(HrPayslip, self).compute_sheet()

    def action_payslip_done(self):
        res = super(HrPayslip, self).action_payslip_done()
        for payslip in self:
            # Mark linked encashments as paid
            encashments = self.env['hr.leave.encashment'].search([
                ('payslip_id', '=', payslip.id),
                ('state', '=', 'approved')
            ])
            encashments.action_pay()
        return res

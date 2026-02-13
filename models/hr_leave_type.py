from odoo import models, fields

class HrLeaveType(models.Model):
    _inherit = 'hr.leave.type'

    auto_encash = fields.Boolean(
        string='Auto Encash at Year End', 
        default=False, 
        help="If checked, unused leaves of this type will be automatically encashed at the end of the year."
    )

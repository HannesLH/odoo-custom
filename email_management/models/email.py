from odoo import fields, models


class EmailManagementEmail(models.Model):
    _name = 'email_management.email'
    _description = "Managed Email"
    _order = 'create_date desc'

    name = fields.Char(string="Subject", required=True)
    recipient = fields.Char(required=True)
    body = fields.Html()
    state = fields.Selection(
        [('draft', "Draft"), ('sent', "Sent")],
        default='draft',
        required=True,
    )

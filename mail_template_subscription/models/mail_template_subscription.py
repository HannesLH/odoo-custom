from odoo import api, fields, models, tools
from odoo.tools import SQL


class MailTemplateSubscription(models.Model):
    """ One row per (internal user, subscribable template).

    This model is a read-only SQL view: it stores nothing itself. The only
    persisted data are the opt-outs in ``mail_template_subscription_optout_rel``.
    Writing ``is_subscribed`` adds or removes such an opt-out row.
    """
    _name = 'mail.template.subscription'
    _description = "Mail Template Subscription"
    _auto = False
    _order = 'user_id, template_id'

    user_id = fields.Many2one('res.users', string="User", readonly=True)
    template_id = fields.Many2one('mail.template', string="Email Template", readonly=True)
    template_model_id = fields.Many2one(related='template_id.model_id', string="Applies to")
    is_subscribed = fields.Boolean(
        string="Subscribed",
        compute='_compute_is_subscribed',
        compute_sql='_compute_sql_is_subscribed',
        compute_sudo=True,
        inverse='_inverse_is_subscribed',
    )

    def init(self):
        tools.drop_view_if_exists(self.env.cr, self._table)
        self.env.cr.execute(SQL("""
            CREATE OR REPLACE VIEW %s AS (
                SELECT u.id::bigint * 1000000 + t.id AS id,
                       u.id AS user_id,
                       t.id AS template_id
                  FROM res_users u
            CROSS JOIN mail_template t
                 WHERE t.is_user_subscribable
                   AND t.active
                   AND u.active
                   AND NOT u.share
            )
        """, SQL.identifier(self._table)))

    @api.depends('template_id')
    def _compute_display_name(self):
        for line in self:
            line.display_name = line.template_id.display_name

    @api.depends('user_id.optout_template_ids', 'template_id')
    def _compute_is_subscribed(self):
        for line in self:
            line.is_subscribed = line.template_id not in line.user_id.optout_template_ids

    def _compute_sql_is_subscribed(self, table):
        # Lets the ORM search, filter and group on is_subscribed directly in SQL
        return SQL("""
            NOT EXISTS (
                SELECT 1 FROM mail_template_subscription_optout_rel rel
                 WHERE rel.user_id = %s AND rel.template_id = %s
            )
        """, table.user_id, table.template_id)

    def _inverse_is_subscribed(self):
        for user in self.user_id:
            lines = self.filtered(lambda line: line.user_id == user)
            subscribed = lines.filtered('is_subscribed')
            user._set_mail_template_subscription(subscribed.template_id, subscribe=True)
            user._set_mail_template_subscription((lines - subscribed).template_id, subscribe=False)

    def action_subscribe(self):
        """ Bulk action: subscribe the selected lines (re-uses the inverse). """
        self.is_subscribed = True

    def action_unsubscribe(self):
        """ Bulk action: unsubscribe the selected lines (re-uses the inverse). """
        self.is_subscribed = False

    @api.model
    def _get_unsubscribed_counts(self, field_name, records):
        """ Number of unsubscribed lines per user or template, as a dict {record_id: count}. """
        groups = self._read_group(
            [(field_name, 'in', records.ids), ('is_subscribed', '=', False)],
            groupby=[field_name],
            aggregates=['__count'],
        )
        return {record.id: count for record, count in groups}

    @api.model
    def _action_open(self, name, domain, context=None):
        """ Window action used by the smart buttons on templates and users. """
        return {
            'type': 'ir.actions.act_window',
            'name': name,
            'res_model': self._name,
            'view_mode': 'list',
            'domain': domain,
            'context': {'search_default_unsubscribed': 1, **(context or {})},
        }

from odoo import fields, models
from odoo.tools.mail import email_normalize, email_split_and_format


class MailTemplate(models.Model):
    _inherit = 'mail.template'

    is_user_subscribable = fields.Boolean(
        string="User Subscription Allowed",
        help="If enabled, internal users can opt out of this template from their "
             "user profile. Opted-out users will not receive emails or follower "
             "notifications generated from this template.",
    )
    optout_user_ids = fields.Many2many(
        comodel_name='res.users',
        relation='mail_template_subscription_optout_rel',
        column1='template_id',
        column2='user_id',
        string="Opted-out Users",
    )
    optout_user_count = fields.Integer(
        string="Unsubscribed Users",
        compute='_compute_optout_user_count',
    )

    def _compute_optout_user_count(self):
        counts = self.env['mail.template.subscription']._get_unsubscribed_counts('template_id', self)
        for template in self:
            template.optout_user_count = counts.get(template.id, 0)

    def action_view_optout_users(self):
        self.ensure_one()
        return self.env['mail.template.subscription']._action_open(
            name=self.env._("Subscriptions: %(template)s", template=self.display_name),
            domain=[('template_id', '=', self.id)],
            context={'hide_template_column': True},
        )

    # ------------------------------------------------------------
    # SENDING FILTER
    # ------------------------------------------------------------

    def _get_optout_recipients(self):
        """ Partners and normalized emails of the users who opted out of this
        template. Empty if the template is not (or no longer) subscribable. """
        self.ensure_one()
        template = self.sudo()
        if not template.is_user_subscribable:
            return self.env['res.partner'], set()
        partners = template.optout_user_ids.partner_id
        return partners, set(partners.mapped('email_normalized')) - {False}

    def _generate_template_recipients(self, res_ids, render_fields,
                                      allow_suggested=False,
                                      find_or_create_partners=False,
                                      render_results=None):
        """ Covers every path that renders recipients from a template:
        ``send_mail`` (direct mail.mail), the composer in mass-mail mode and the
        explicit recipients of the composer in comment mode. """
        render_results = super()._generate_template_recipients(
            res_ids, render_fields,
            allow_suggested=allow_suggested,
            find_or_create_partners=find_or_create_partners,
            render_results=render_results,
        )
        optout_partners, optout_emails = self._get_optout_recipients()
        if not optout_partners:
            return render_results

        # also catch other partners sharing an opted-out user's email address
        all_pids = {
            pid for values in render_results.values()
            for field in ('partner_ids', 'partner_cc_ids') for pid in values.get(field) or []
        }
        all_partners = self.env['res.partner'].sudo().browse(all_pids)
        blocked_pids = set(optout_partners.ids) | set(
            all_partners.filtered(lambda p: p.email_normalized in optout_emails).ids
        )

        for values in render_results.values():
            for field in ('partner_ids', 'partner_cc_ids'):
                if values.get(field):
                    values[field] = [pid for pid in values[field] if pid not in blocked_pids]
            for field in ('email_to', 'email_cc'):
                if values.get(field):
                    values[field] = ', '.join(
                        email for email in email_split_and_format(values[field])
                        if email_normalize(email) not in optout_emails
                    )
        return render_results

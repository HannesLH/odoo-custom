from odoo import Command, fields, models


class ResUsers(models.Model):
    _inherit = 'res.users'

    optout_template_ids = fields.Many2many(
        comodel_name='mail.template',
        relation='mail_template_subscription_optout_rel',
        column1='user_id',
        column2='template_id',
        string="Opted-out Templates",
        domain=[('is_user_subscribable', '=', True)],
    )
    mail_template_subscription_ids = fields.One2many(
        comodel_name='mail.template.subscription',
        inverse_name='user_id',
        string="Email Subscriptions",
        user_writeable=True,
    )
    optout_template_count = fields.Integer(
        string="Unsubscribed Templates",
        compute='_compute_optout_template_count',
    )

    def _set_mail_template_subscription(self, templates, subscribe):
        """ Single entry point to (un)subscribe this user from ``templates``.

        Callers must have checked access beforehand: the opt-out relation and
        the chatter log are written as superuser, so that a normal user can
        manage their own subscriptions without write access on res.users.
        Only real changes are written and logged in the user's chatter.
        """
        self.ensure_one()
        user = self.sudo()
        if subscribe:
            changed = templates & user.optout_template_ids
            user.optout_template_ids = [Command.unlink(template.id) for template in changed]
        else:
            changed = templates - user.optout_template_ids
            user.optout_template_ids = [Command.link(template.id) for template in changed]

        author = self.env.user.partner_id
        for template in changed:
            if subscribe:
                body = self.env._("Subscribed to email template \"%(template)s\"", template=template.display_name)
            else:
                body = self.env._("Unsubscribed from email template \"%(template)s\"", template=template.display_name)
            user._message_log(body=body, author_id=author.id)
        return changed

    def _compute_optout_template_count(self):
        counts = self.env['mail.template.subscription']._get_unsubscribed_counts('user_id', self)
        for user in self:
            user.optout_template_count = counts.get(user.id, 0)

    def action_view_optout_templates(self):
        self.ensure_one()
        return self.env['mail.template.subscription']._action_open(
            name=self.env._("Subscriptions: %(user)s", user=self.display_name),
            domain=[('user_id', '=', self.id)],
            context={'hide_user_column': True},
        )

from odoo import models


class MailThread(models.AbstractModel):
    _inherit = 'mail.thread'

    def _notify_get_recipients(self, message, **kwargs):
        """ Last line of defence: removes opted-out users even if they are
        followers or explicitly added as recipients, both for inbox and email
        notifications. Only active when a subscribable template is being sent
        (see ``mail.compose.message._action_send_mail_comment``). """
        recipients_data = super()._notify_get_recipients(message, **kwargs)
        template_id = self.env.context.get('mail_template_subscription_template_id')
        if not template_id:
            return recipients_data
        template = self.env['mail.template'].browse(template_id)
        optout_partners, optout_emails = template._get_optout_recipients()
        if not optout_partners:
            return recipients_data
        return [
            recipient for recipient in recipients_data
            if recipient['id'] not in optout_partners.ids
            and recipient['email_normalized'] not in optout_emails
        ]

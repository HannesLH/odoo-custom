from odoo import models


class MailComposeMessage(models.TransientModel):
    _inherit = 'mail.compose.message'

    def _action_send_mail_comment(self, res_ids):
        """ In comment mode the template is rendered into a mail.message which is
        then notified to followers. mail.message does not know its template, so
        we pass it through the context to ``mail.thread._notify_get_recipients``.
        This also covers ``message_post_with_source`` (e.g. tracking templates). """
        if self.template_id.sudo().is_user_subscribable:
            self = self.with_context(mail_template_subscription_template_id=self.template_id.id)
        return super()._action_send_mail_comment(res_ids)

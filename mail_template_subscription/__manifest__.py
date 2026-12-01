{
    'name': "Mail Template Subscriptions",
    'summary': "Let users opt out of selected automated email templates",
    'description': """
Administrators flag mail templates as "user subscribable". Users can then
opt out of each flagged template from their user profile. Opted-out users
are filtered from all template-based sending paths, including follower
notifications. Every change is logged in the user's chatter.
    """,
    'author': "Hannes",
    'category': 'Productivity/Discuss',
    'version': '1.0',
    'license': 'LGPL-3',
    'depends': ['mail'],
    'data': [
        'security/ir.access.csv',
        'data/mail_template_data.xml',
        'views/mail_template_views.xml',
        'views/mail_template_subscription_views.xml',
        'views/res_users_views.xml',
    ],
    'installable': True,
    'application': False,
}

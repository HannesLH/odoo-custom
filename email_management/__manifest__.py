{
    'name': "Email Management",
    'summary': "Manage and track emails",
    'author': "Hannes",
    'category': 'Productivity',
    'version': '1.0',
    'license': 'LGPL-3',
    'depends': ['base'],
    'data': [
        'security/ir.model.access.csv',
        'views/email_views.xml',
        'views/menus.xml',
    ],
    'application': True,
    'installable': True,
}

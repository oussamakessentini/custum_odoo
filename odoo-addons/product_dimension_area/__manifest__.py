{
    'name': 'Mirror Sales',
    'version': '1.0',
    'category': 'Sales',
    'summary': 'Manages the sale of custom-sized mirrors and updates raw material stock via manufacturing orders.',
    'description': """
        This module allows defining dimensions (width and length) for mirrors
        on sale order lines. It then creates a manufacturing order for each custom mirror sold,
        automatically consuming a part of the raw mirror plates from stock.
    """,
    'author': 'Almut007',
    'depends': ['sale', 'product'], # Dependances essentielles
    'data': [
        'views/product_views.xml',
        'views/sale_order_views.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': True,
    'license': 'LGPL-3',
}

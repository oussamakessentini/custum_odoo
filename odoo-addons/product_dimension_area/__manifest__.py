{
    'name': 'Vente Verre & Miroir (m², façonnage, trous)',
    'version': '18.0.1.1.0',
    'category': 'Sales',
    'summary': "Vente de verre et miroir sur mesure : surface en m², façonnage au mètre linéaire, trous et encoches",
    'description': """
Vente de verre / miroir sur mesure
==================================

* Sur la ligne de vente : largeur (mm), hauteur (mm) et nombre de pièces.
* La quantité de la ligne est calculée en m² (largeur x hauteur x pièces), avec une surface minimum par pièce.
* Le prix du produit est le prix au m² : listes de prix, taxes, facture et stock fonctionnent nativement.
* Façonnage facturé au mètre linéaire, trous et encoches à l'unité, en lignes liées automatiques.
* Les dimensions sont reprises sur la facture et sur le devis imprimé.
""",
    'author': 'Oussama Kessentini',
    'website': 'https://github.com/oussamakessentini/custum_odoo',
    'depends': ['sale', 'account', 'uom'],
    'data': [
        'data/product_data.xml',
        'views/product_views.xml',
        'views/sale_order_views.xml',
        'views/account_move_views.xml',
        'report/sale_report_templates.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}

from odoo import fields, models

GLASS_TYPES = [
    ('glass', "Verre / miroir (vendu au m²)"),
    ('edge', "Façonnage (au mètre linéaire)"),
    ('hole', "Trou (à l'unité)"),
    ('notch', "Encoche (à l'unité)"),
]


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    glass_type = fields.Selection(
        GLASS_TYPES,
        string="Type verrerie",
        help="Verre / miroir : la quantité vendue est calculée en m² à partir des dimensions.\n"
             "Façonnage : facturé au mètre linéaire (périmètre des pièces).\n"
             "Trou / Encoche : facturé à l'unité.",
    )
    largeur = fields.Integer(string="Largeur par défaut (mm)")
    hauteur = fields.Integer(string="Hauteur par défaut (mm)")
    glass_min_area = fields.Float(
        string="Surface minimum facturée / pièce (m²)",
        digits=(16, 4),
        help="Si la surface d'une pièce est plus petite, c'est cette surface qui est facturée. "
             "Exemple : 0.25 = toute pièce est facturée au moins 0,25 m².",
    )

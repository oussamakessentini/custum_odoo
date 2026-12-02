from odoo import models


class SaleOrder(models.Model):
    _inherit = 'sale.order'

    def _get_copiable_order_lines(self):
        # Les lignes de façonnage / trous sont recréées automatiquement
        # à partir de la ligne de verre : on ne les duplique pas.
        return super()._get_copiable_order_lines().filtered(lambda l: not l.glass_parent_line_id)

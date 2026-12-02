from odoo import fields, models


class AccountMoveLine(models.Model):
    _inherit = 'account.move.line'

    largeur = fields.Integer(string="Largeur (mm)")
    hauteur = fields.Integer(string="Hauteur (mm)")
    nb_pieces = fields.Integer(string="Pièces")

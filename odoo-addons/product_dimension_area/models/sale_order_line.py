from odoo import api, fields, models
from odoo.tools import float_compare

from .product_template import GLASS_TYPES

# Champs dont la modification doit mettre à jour les lignes de façonnage / trous.
GLASS_SYNC_FIELDS = {
    'product_id', 'largeur', 'hauteur', 'nb_pieces',
    'faconnage_product_id', 'nb_trous', 'trou_product_id',
    'nb_encoches', 'encoche_product_id', 'sequence',
}


class SaleOrderLine(models.Model):
    _inherit = 'sale.order.line'

    glass_type = fields.Selection(GLASS_TYPES, related='product_id.glass_type', string="Type verrerie")

    # --- Dimensions -------------------------------------------------------
    largeur = fields.Integer(
        string="Largeur (mm)",
        compute='_compute_glass_default_dims', store=True, readonly=False, precompute=True)
    hauteur = fields.Integer(
        string="Hauteur (mm)",
        compute='_compute_glass_default_dims', store=True, readonly=False, precompute=True)
    nb_pieces = fields.Integer(string="Pièces", default=1)

    surface_unitaire = fields.Float(
        string="Surface / pièce (m²)", digits=(16, 4),
        compute='_compute_glass_measures', store=True, precompute=True)
    surface_facturee = fields.Float(
        string="Surface facturée (m²)", digits=(16, 4),
        compute='_compute_glass_measures', store=True, precompute=True,
        help="Surface totale facturée = max(surface pièce, surface minimum) x pièces")
    perimetre_ml = fields.Float(
        string="Périmètre (ml)", digits=(16, 3),
        compute='_compute_glass_measures', store=True, precompute=True,
        help="Périmètre total à façonner = 2 x (L + H) x pièces, en mètres linéaires")
    glass_dim_label = fields.Char(string="Dimensions", compute='_compute_glass_dim_label')

    # --- Façonnage / trous / encoches -------------------------------------
    faconnage_product_id = fields.Many2one(
        'product.product', string="Façonnage",
        domain=[('glass_type', '=', 'edge')])
    nb_trous = fields.Integer(string="Trous / pièce")
    trou_product_id = fields.Many2one(
        'product.product', string="Type de trou",
        domain=[('glass_type', '=', 'hole')])
    nb_encoches = fields.Integer(string="Encoches / pièce")
    encoche_product_id = fields.Many2one(
        'product.product', string="Type d'encoche",
        domain=[('glass_type', '=', 'notch')])

    glass_parent_line_id = fields.Many2one(
        'sale.order.line', string="Ligne de verre d'origine",
        ondelete='cascade', index='btree_not_null', copy=False, readonly=True)
    glass_child_line_ids = fields.One2many(
        'sale.order.line', 'glass_parent_line_id', string="Façonnage / trous liés")

    # ----------------------------------------------------------------------
    # Calculs
    # ----------------------------------------------------------------------
    def _is_glass_line(self):
        self.ensure_one()
        return bool(not self.display_type and self.glass_type == 'glass' and self.largeur > 0 and self.hauteur > 0)

    @api.depends('product_id')
    def _compute_glass_default_dims(self):
        for line in self:
            tmpl = line.product_id.product_tmpl_id
            if tmpl.glass_type == 'glass':
                line.largeur = tmpl.largeur
                line.hauteur = tmpl.hauteur
            else:
                line.largeur = 0
                line.hauteur = 0

    @api.depends('largeur', 'hauteur', 'nb_pieces', 'product_id.glass_min_area')
    def _compute_glass_measures(self):
        for line in self:
            if line.largeur > 0 and line.hauteur > 0:
                pieces = max(line.nb_pieces, 0)
                surface = line.largeur * line.hauteur / 1_000_000.0
                billed = max(surface, line.product_id.glass_min_area or 0.0)
                line.surface_unitaire = surface
                line.surface_facturee = billed * pieces
                line.perimetre_ml = 2 * (line.largeur + line.hauteur) / 1000.0 * pieces
            else:
                line.surface_unitaire = line.surface_facturee = line.perimetre_ml = 0.0

    @api.depends('largeur', 'hauteur', 'nb_pieces', 'surface_facturee')
    def _compute_glass_dim_label(self):
        for line in self:
            if line.largeur > 0 and line.hauteur > 0:
                line.glass_dim_label = "%s x %s mm - %s pièce(s) - %.3f m²" % (
                    line.largeur, line.hauteur, line.nb_pieces, line.surface_facturee)
            else:
                line.glass_dim_label = False

    def _glass_convert(self, qty, ref_xmlid):
        """Convertit qty (exprimée dans l'unité de référence ref_xmlid : m² ou m)
        vers l'unité de la ligne si elle est de la même catégorie."""
        self.ensure_one()
        ref_uom = self.env.ref(ref_xmlid, raise_if_not_found=False)
        if ref_uom and self.product_uom and self.product_uom.category_id == ref_uom.category_id:
            return ref_uom._compute_quantity(qty, self.product_uom, round=False)
        return qty

    @api.depends('display_type', 'product_id', 'product_packaging_qty',
                 'largeur', 'hauteur', 'nb_pieces', 'surface_facturee')
    def _compute_product_uom_qty(self):
        super()._compute_product_uom_qty()
        for line in self:
            if line._is_glass_line():
                line.product_uom_qty = line._glass_convert(line.surface_facturee, 'uom.uom_square_meter')

    # ----------------------------------------------------------------------
    # Lignes de service liées (façonnage, trous, encoches)
    # ----------------------------------------------------------------------
    def _glass_service_needs(self):
        """Retourne [(produit, quantité)] des services à facturer pour cette ligne de verre."""
        self.ensure_one()
        if not self._is_glass_line():
            return []
        pieces = max(self.nb_pieces, 0)
        needs = []
        if self.faconnage_product_id and self.perimetre_ml:
            needs.append((self.faconnage_product_id, self.perimetre_ml, 'uom.product_uom_meter'))
        if self.trou_product_id and self.nb_trous > 0:
            needs.append((self.trou_product_id, self.nb_trous * pieces, None))
        if self.encoche_product_id and self.nb_encoches > 0:
            needs.append((self.encoche_product_id, self.nb_encoches * pieces, None))
        return needs

    def _glass_child_name(self, product):
        self.ensure_one()
        return "%s\npour : %s (%s)" % (product.display_name, self.product_id.display_name, self.glass_dim_label or '')

    def _sync_glass_service_lines(self):
        to_create = []
        to_unlink = self.browse()
        no_sync = self.with_context(glass_no_sync=True)
        for line in no_sync:
            if line.glass_parent_line_id or line.display_type:
                continue
            if line.order_id.state not in ('draft', 'sent'):
                continue
            needs = {}
            for product, qty, ref_uom in line._glass_service_needs():
                prev = needs.get(product.id, (product, 0.0, ref_uom))
                needs[product.id] = (product, prev[1] + qty, ref_uom)
            for child in line.glass_child_line_ids:
                need = needs.pop(child.product_id.id, None)
                if not need:
                    to_unlink |= child
                    continue
                qty = child._glass_convert(need[1], need[2]) if need[2] else need[1]
                vals = {}
                if float_compare(child.product_uom_qty, qty, precision_digits=4):
                    vals['product_uom_qty'] = qty
                name = line._glass_child_name(need[0])
                if child.name != name:
                    vals['name'] = name
                if child.sequence != line.sequence:
                    vals['sequence'] = line.sequence
                if vals:
                    child.write(vals)
            for product, qty, ref_uom in needs.values():
                to_create.append({
                    'order_id': line.order_id.id,
                    'product_id': product.id,
                    'product_uom_qty': qty,
                    'glass_parent_line_id': line.id,
                    'sequence': line.sequence,
                    'name': line._glass_child_name(product),
                    '_glass_ref_uom': ref_uom,
                })
        if to_unlink:
            to_unlink.with_context(glass_no_sync=True).unlink()
        if to_create:
            ref_uoms = [vals.pop('_glass_ref_uom') for vals in to_create]
            children = no_sync.create(to_create)
            # Conversion m -> unité du produit (ex. cm) une fois l'unité connue
            for child, ref_uom in zip(children, ref_uoms):
                if ref_uom:
                    qty = child._glass_convert(child.product_uom_qty, ref_uom)
                    if float_compare(child.product_uom_qty, qty, precision_digits=4):
                        child.product_uom_qty = qty

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        # La quantité par défaut (1) empêche le calcul automatique lors d'une création
        # par code / import : on applique la surface si aucune quantité n'est fournie.
        for line, vals in zip(lines, vals_list):
            if 'product_uom_qty' not in vals and line._is_glass_line():
                line.with_context(glass_no_sync=True).product_uom_qty = \
                    line._glass_convert(line.surface_facturee, 'uom.uom_square_meter')
        if not self.env.context.get('glass_no_sync'):
            lines._sync_glass_service_lines()
        return lines

    def write(self, vals):
        res = super().write(vals)
        if not self.env.context.get('glass_no_sync') and GLASS_SYNC_FIELDS & set(vals):
            self._sync_glass_service_lines()
        return res

    # ----------------------------------------------------------------------
    # Facturation
    # ----------------------------------------------------------------------
    def _prepare_invoice_line(self, **optional_values):
        res = super()._prepare_invoice_line(**optional_values)
        if self.largeur > 0 and self.hauteur > 0 and not self.display_type:
            res.update({
                'largeur': self.largeur,
                'hauteur': self.hauteur,
                'nb_pieces': self.nb_pieces,
            })
            if self.glass_dim_label and self.glass_dim_label not in (res.get('name') or ''):
                res['name'] = "%s\n%s" % (res.get('name') or '', self.glass_dim_label)
        return res

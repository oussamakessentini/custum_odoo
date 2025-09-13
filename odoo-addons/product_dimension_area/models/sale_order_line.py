from odoo import models, fields, api
import logging
_logger = logging.getLogger(__name__)


class ProductTemplate(models.Model):
    _inherit = 'product.template'

    largeur = fields.Integer(string="Largeur", digits='Product Unit of Measure')
    hauteur = fields.Integer(string="Hauteur", digits='Product Unit of Measure')

class SaleOrder(models.Model):
    _inherit = 'sale.order.line'

    # New fields for width and length
    largeur = fields.Integer(string='Largeur', digits='Product Unit of Measure')
    hauteur = fields.Integer(string='Longueur', digits='Product Unit of Measure')

    price_unit = fields.Float(string='Prix au m²', digits='Product Price')

    production_ids = fields.One2many(
        'mrp.production',
        'sale_line_id',
        string='Ordres de Fabrication',
        readonly=True,
    )

    # Override the default price calculation
    @api.depends('product_id', 'product_uom_qty', 'largeur', 'hauteur', 'price_unit', 'tax_id', 'discount')
    def _compute_amount(self):
        """
        Compute the amounts of the Sale Order line.
        """
        _logger.info(f"_compute_amount called")
        # Call the original _compute_amount first to get base Odoo calculations
        super()._compute_amount()

        for line in self:
            # Only apply custom dimension calculation if both largeur and hauteur are set
            if line.largeur and line.hauteur:
                # _logger.info(f"Calculating custom price for line {line.name}: Largeur={line.largeur}, Hauteur={line.hauteur}")

                # Convert mm to meters for area calculation (if price_unit is per m²)
                width_m = line.largeur / 1000.0
                length_m = line.hauteur / 1000.0

                # Calculate the area in square meters
                area_sqm = width_m * length_m

                # Assuming 'price_unit' on the line is the price per square meter of the product
                # If your product's price is NOT per square meter, you'll need another field
                # For example, a 'price_per_sqm' on the product, then assign it to price_unit or use directly.
                
                # Calculate the subtotal based on area, quantity, unit price, and discount
                # line.product_uom_qty is the number of 'items' (e.g., number of glass panes)
                # area_sqm is the area of a single pane
                # price_unit is the price per square meter of the material
                
                # So total price for this line will be:
                # (Area per item * Quantity of items) * Price per Area Unit * (1 - Discount)
                total_area_for_line = area_sqm * line.product_uom_qty
                
                price_before_tax = total_area_for_line * line.price_unit * (1 - (line.discount or 0.0) / 100.0)
                
                taxes = line.tax_id.compute_all(
                    price_before_tax,
                    currency=line.currency_id,
                    quantity=1,
                    product=line.product_id,
                    partner=line.order_id.partner_shipping_id,
                )
                line.update({
                    'price_subtotal': taxes['total_excluded'],
                    'price_total': taxes['total_included'],
                    'price_tax': taxes['total_included'] - taxes['total_excluded']
                })
            # else:
            #     # If dimensions are not set, Odoo's default _compute_amount (called via super()) will handle it.
            #     # No explicit 'else' block needed here unless you want different custom behavior.

    @api.onchange('product_id')
    def product_id_change(self):
        _logger.info(f"product_id_change called")
        try:
            res = super().product_id_change()
        except AttributeError:
            res = {}
        if self.product_id:
            self.largeur = self.product_id.largeur
            self.hauteur = self.product_id.hauteur
        else:
            self.largeur = 0.0
            self.hauteur = 0.0
        return res

    def _action_launch_stock_rule(self, previous_products=None):
        _logger.info(f"_action_launch_stock_rule called")
        productions = self.env['mrp.production']
        sale_lines_to_procure = self.env['sale.order.line']
        for line in self:
            if line.product_id and line.product_id.is_custom_mirror:
                custom_product = line.product_id
                if not custom_product:
                    raise UserError(_("Le produit miroir '%s' n'existe pas en tant que variant." % line.product_id.name))
                production_vals = {
                    'product_id': custom_product.id,
                    'product_qty': line.product_uom_qty,
                    'product_uom_id': line.product_uom.id,
                    'origin': line.order_id.name,
                    'sale_line_id': line.id,
                }
                productions |= self.env['mrp.production'].create(production_vals)
            else:
                sale_lines_to_procure |= line
        if sale_lines_to_procure:
            super(SaleOrderLine, sale_lines_to_procure)._action_launch_stock_rule(previous_products=previous_products)
        return productions


# Cette classe surchargera le modèle "sale.order" pour que les totaux se mettent à jour.
class SaleOrder(models.Model):
    _inherit = "sale.order"
    
    amount_untaxed = fields.Monetary(
        compute='_compute_amounts_and_taxes',
        store=True, readonly=True,
        tracking=4,
        help="The amount without tax.",
    )
    amount_tax = fields.Monetary(
        compute='_compute_amounts_and_taxes',
        store=True, readonly=True,
    )
    amount_total = fields.Monetary(
        string='Total',
        compute='_compute_amounts_and_taxes',
        store=True, readonly=True,
        tracking=5,
    )
    
    # Surcharge de la méthode de calcul des montants
    # Ajoutez 'order_line.largeur' et 'order_line.hauteur' dans le décorateur @api.depends
    @api.depends('order_line.price_total', 'order_line.tax_id', 'order_line.largeur', 'order_line.hauteur')
    def _compute_amounts_and_taxes(self):
        _logger.info(f"_compute_amounts_and_taxes called")
        for order in self:
            amount_untaxed = amount_tax = 0.0
            for line in order.order_line:
                _logger.info(f"{line.price_subtotal} called")
                amount_untaxed += line.price_subtotal
                amount_tax += line.price_tax
            order.update({
                'amount_untaxed': order.currency_id.round(amount_untaxed),
                'amount_tax': order.currency_id.round(amount_tax),
                'amount_total': amount_untaxed + amount_tax,
            })
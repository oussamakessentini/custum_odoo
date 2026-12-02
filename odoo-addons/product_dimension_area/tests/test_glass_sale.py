from odoo.tests import Form, tagged
from odoo.addons.sale.tests.common import SaleCommon


@tagged('post_install', '-at_install')
class TestGlassSale(SaleCommon):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        m2 = cls.env.ref('uom.uom_square_meter')
        cls.tax = cls.env['account.tax'].create({'name': 'TVA 19%', 'amount': 19.0, 'type_tax_use': 'sale'})
        cls.glass = cls.env['product.product'].create({
            'name': 'Verre clair 6 mm',
            'type': 'consu',
            'glass_type': 'glass',
            'uom_id': m2.id,
            'uom_po_id': m2.id,
            'list_price': 100.0,          # 100 / m²
            'glass_min_area': 0.25,
            'taxes_id': [(6, 0, cls.tax.ids)],
            'invoice_policy': 'order',
        })
        cls.jpp = cls.env.ref('product_dimension_area.product_faconnage_jpp')
        cls.jpp.list_price = 5.0          # 5 / ml
        cls.jpp.taxes_id = [(6, 0, cls.tax.ids)]
        cls.trou = cls.env.ref('product_dimension_area.product_trou_standard')
        cls.trou.list_price = 3.0
        cls.trou.taxes_id = [(6, 0, cls.tax.ids)]

    def _new_order(self):
        return self.env['sale.order'].create({'partner_id': self.partner.id})

    def test_area_quantity_and_amounts(self):
        order = self._new_order()
        line = self.env['sale.order.line'].create({
            'order_id': order.id, 'product_id': self.glass.id,
            'largeur': 1000, 'hauteur': 800, 'nb_pieces': 2,
        })
        # 1.0 x 0.8 = 0.8 m² x 2 = 1.6 m²
        self.assertAlmostEqual(line.product_uom_qty, 1.6)
        self.assertAlmostEqual(line.price_subtotal, 160.0)
        self.assertAlmostEqual(order.amount_untaxed, 160.0)
        self.assertAlmostEqual(order.amount_total, 190.4)
        self.assertAlmostEqual(order.tax_totals['total_amount_currency'], 190.4)

    def test_minimum_area(self):
        order = self._new_order()
        line = self.env['sale.order.line'].create({
            'order_id': order.id, 'product_id': self.glass.id,
            'largeur': 200, 'hauteur': 300, 'nb_pieces': 3,
        })
        # 0.06 m² < 0.25 m² minimum -> 0.25 x 3 = 0.75 m²
        self.assertAlmostEqual(line.product_uom_qty, 0.75)
        self.assertAlmostEqual(line.price_subtotal, 75.0)

    def test_services_lines_and_invoice(self):
        order = self._new_order()
        line = self.env['sale.order.line'].create({
            'order_id': order.id, 'product_id': self.glass.id,
            'largeur': 1000, 'hauteur': 500, 'nb_pieces': 2,
            'faconnage_product_id': self.jpp.id,
            'trou_product_id': self.trou.id, 'nb_trous': 4,
        })
        children = line.glass_child_line_ids
        self.assertEqual(len(children), 2)
        edge = children.filtered(lambda l: l.product_id == self.jpp)
        hole = children.filtered(lambda l: l.product_id == self.trou)
        # périmètre 2 x (1 + 0.5) x 2 pièces = 6 ml ; trous 4 x 2 = 8
        self.assertAlmostEqual(edge.product_uom_qty, 6.0)
        self.assertAlmostEqual(hole.product_uom_qty, 8.0)
        # verre 1.0 m² x 100 + 6 x 5 + 8 x 3 = 154
        self.assertAlmostEqual(order.amount_untaxed, 154.0)

        # Modification des dimensions -> mise à jour des lignes liées
        line.write({'nb_pieces': 1, 'nb_trous': 0})
        self.assertAlmostEqual(line.product_uom_qty, 0.5)
        self.assertEqual(line.glass_child_line_ids.product_id, self.jpp)
        self.assertAlmostEqual(line.glass_child_line_ids.product_uom_qty, 3.0)
        self.assertAlmostEqual(order.amount_untaxed, 65.0)

        order.action_confirm()
        invoice = order._create_invoices()
        self.assertAlmostEqual(invoice.amount_untaxed, 65.0)
        self.assertAlmostEqual(invoice.amount_total, order.amount_total)
        glass_inv_line = invoice.invoice_line_ids.filtered(lambda l: l.product_id == self.glass)
        self.assertEqual(glass_inv_line.largeur, 1000)
        self.assertEqual(glass_inv_line.nb_pieces, 1)
        self.assertIn('1000 x 500 mm', glass_inv_line.name)

    def test_form_and_copy(self):
        with Form(self.env['sale.order']) as so_form:
            so_form.partner_id = self.partner
            with so_form.order_line.new() as l:
                l.product_id = self.glass
                l.largeur = 2000
                l.hauteur = 1000
                l.nb_pieces = 1
                l.faconnage_product_id = self.jpp
                self.assertAlmostEqual(l.product_uom_qty, 2.0)
        order = so_form.save()
        self.assertEqual(len(order.order_line), 2)
        self.assertAlmostEqual(order.amount_untaxed, 200.0 + 6.0 * 5.0)
        copy = order.copy()
        self.assertEqual(len(copy.order_line), 2, "les lignes de façonnage ne doivent pas être dupliquées")
        self.assertAlmostEqual(copy.amount_untaxed, order.amount_untaxed)
        # Suppression de la ligne de verre -> suppression du façonnage lié
        copy.order_line.filtered(lambda l: l.product_id == self.glass).unlink()
        self.assertFalse(copy.order_line)
        # Ventes au pourcentage (pdf) : le rapport s'affiche
        html = self.env['ir.actions.report']._render_qweb_html('sale.action_report_saleorder', order.ids)[0]
        self.assertIn(b'2000 x 1000 mm', html)

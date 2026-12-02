"""Migration depuis la version 1.0 du module.

Avant : quantité = nombre de pièces, et le montant était recalculé à part (bug facture).
Après : quantité = surface en m², nombre de pièces dans `nb_pieces`.

On reprend le nombre de pièces des anciennes lignes qui ont des dimensions.
Les commandes déjà confirmées ne sont pas modifiées.
"""


def migrate(cr, version):
    if not version:
        return
    cr.execute("""
        UPDATE sale_order_line
           SET nb_pieces = GREATEST(ROUND(product_uom_qty)::int, 1)
         WHERE COALESCE(largeur, 0) > 0
           AND COALESCE(hauteur, 0) > 0
    """)

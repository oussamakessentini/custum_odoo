# custum_odoo – Odoo 18 Community pour la vente de verre et miroir

Vente en gros et au détail de verre, miroir, façonnage, trous et accessoires.

## Module `product_dimension_area` – Vente Verre & Miroir

### Principe
La **quantité** de la ligne de vente est la **surface en m²**, calculée à partir des dimensions.
Le prix du produit est donc le **prix au m²**. Résultat : listes de prix (gros / détail), remises,
taxes, totaux, **facture** et stock fonctionnent de façon standard (aucun montant recalculé à la main).

| Saisie sur la ligne | Calcul |
|---|---|
| Largeur (mm), Hauteur (mm), Pièces | Quantité = max(L × H, surface mini) × pièces (m²) |
| Façonnage (JPP, biseau…) | Ligne liée : 2 × (L + H) × pièces (mètres linéaires) |
| Trous / pièce + type de trou | Ligne liée : trous × pièces (unités) |
| Encoches / pièce + type | Ligne liée : encoches × pièces (unités) |

Les lignes de façonnage / trous sont créées et mises à jour automatiquement à l'enregistrement du devis,
et supprimées avec la ligne de verre. Les dimensions apparaissent sur le devis PDF et sur la facture.

### Configuration (une fois)
1. **Ventes > Configuration > Paramètres** : activer *Unités de mesure*.
2. **Produits verre / miroir** (onglet *Verrerie*) : Type verrerie = *Verre / miroir*,
   unité de mesure **m²**, prix de vente = prix au m², surface minimum (ex. 0,25 m²),
   dimensions par défaut (facultatif).
   Astuce : utiliser des **variantes** (épaisseur 4/5/6/8/10 mm, clair / extra-clair / feuilleté…)
   avec un prix par variante.
3. **Services** (créés par le module, prix à 0 à renseigner) : *Façonnage joint plat poli*,
   *Façonnage biseau* (unité **m**, prix au mètre linéaire), *Trou Ø jusqu'à 20 mm*, *Encoche*.
   Créer d'autres trous (Ø 20–40 mm…) en dupliquant et en gardant le bon *Type verrerie*.
4. **Gros / détail** : *Ventes > Produits > Listes de prix*, une liste par type de client.
5. Accessoires : produits classiques (unité).

### Tests
```bash
odoo -d test -i product_dimension_area --test-tags /product_dimension_area --stop-after-init
```

## Installation / déploiement (Docker)

```bash
cp .env.example .env          # puis mettre un vrai mot de passe dans .env
docker compose up -d
# après une mise à jour du code (git pull) :
docker compose run --rm odoo odoo -d odoo -u product_dimension_area --stop-after-init
docker compose restart odoo
```

Sécurité :
- les mots de passe sont uniquement dans `.env` (non versionné) ;
- PostgreSQL n'est pas exposé sur Internet, Odoo (8069) seulement en local derrière nginx (HTTPS) ;
- le gestionnaire de bases Odoo est désactivé (`list_db = False`).

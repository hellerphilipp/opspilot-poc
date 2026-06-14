#!/usr/bin/env bash
set -euo pipefail

mkdir -p storage/documents

cat > storage/documents/pricing_and_products.md <<'EOF'
# Product Catalog and Pricing

## Classic Hoodie

The Classic Hoodie is available in black, navy, grey, and white.

Available sizes:
- XS
- S
- M
- L
- XL
- XXL

Base pricing:

| Quantity | Price per Hoodie |
|-----------|-----------------|
| 1-24 | CHF 42 |
| 25-99 | CHF 38 |
| 100+ | CHF 35 |

Embroidery:
- CHF 6 per item
- Maximum logo size: 10cm x 10cm

Screen Printing:
- CHF 3 per item
- Up to 3 colors included

Minimum order quantity:
- 10 units

## Performance T-Shirt

Available colors:
- Black
- White
- Royal Blue

Embroidery is not available for Performance T-Shirts.
EOF

cat > storage/documents/production_and_shipping.md <<'EOF'
# Production and Shipping Policy

## Standard Production Times

Orders using screen printing:
- 10-15 business days

Orders using embroidery:
- 12-18 business days

Production begins only after:
1. Artwork approval
2. Quote approval

## Shipping

Standard shipping within Switzerland:
- 1-2 business days

Shipping to EU countries:
- 3-7 business days
EOF

cat > storage/documents/faq_and_policies.md <<'EOF'
# Customer FAQ

## Returns

Custom-branded products cannot be returned unless:
- The product is defective
- The delivered product differs from the approved artwork

## Large Orders

Orders exceeding 1,000 units require manual review.
EOF

echo "Created test documents."

echo
echo "Indexing documents..."
python main.py add-document storage/documents/pricing_and_products.md
python main.py add-document storage/documents/production_and_shipping.md
python main.py add-document storage/documents/faq_and_policies.md

echo
echo "Done."
echo
echo "Try:"
echo "  python main.py chat"


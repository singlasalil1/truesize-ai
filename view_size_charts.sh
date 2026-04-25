#!/bin/bash
# Quick database viewing queries

echo "=== SIZE CHART DATABASE VIEWER ==="
echo ""

# Count
echo "Total products in database:"
sqlite3 truesize.db "SELECT COUNT(*) FROM size_charts;"
echo ""

# By brand
echo "Products by brand:"
sqlite3 truesize.db "SELECT brand, COUNT(*) as count FROM size_charts GROUP BY brand;"
echo ""

# View all products (compact)
echo "All products (compact view):"
sqlite3 -header -column truesize.db "SELECT id, brand, SUBSTR(product_name, 1, 50) as product_name, category, json_extract(size_chart_json, '$.rows[0].size') as first_size FROM size_charts LIMIT 10;"
echo ""

# View full details of first product
echo "First product (full details):"
sqlite3 -json truesize.db "SELECT * FROM size_charts LIMIT 1;" | python3 -m json.tool 2>/dev/null || sqlite3 truesize.db "SELECT * FROM size_charts LIMIT 1;"
echo ""

# View size chart JSON of first product
echo "Size chart JSON of first product:"
sqlite3 truesize.db "SELECT size_chart_json FROM size_charts LIMIT 1;" | python3 -m json.tool 2>/dev/null || sqlite3 truesize.db "SELECT size_chart_json FROM size_charts LIMIT 1;"

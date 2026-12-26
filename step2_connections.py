# STEP 2: connect each paper to its company.
# In Palantir, this connection is called a "link" in the Ontology.

import sqlite3

db = sqlite3.connect("vendor_risk.db")

# Safety check: does every paper belong to a company we know?
lost = db.execute("""
    SELECT document_id FROM document
    WHERE vendor_id NOT IN (SELECT vendor_id FROM vendor)
""").fetchall()
print("Papers with no company:", len(lost))

# The connection: the vendor_id in both tables must be the same.
rows = db.execute("""
    SELECT vendor.name, document.document_id, document.title
    FROM vendor
    JOIN document ON document.vendor_id = vendor.vendor_id
    ORDER BY vendor.vendor_id, document.document_id
""")

# Print each company once, with its papers under it.
current = None
for company, code, title in rows:
    if company != current:
        print(f"\n{company}")
        current = company
    print(f"  -> {code}: {title}")

db.close()

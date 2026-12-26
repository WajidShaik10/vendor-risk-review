# STEP 1: put our data into tables.
# In Palantir, Foundry would do this job.

import csv
import sqlite3

# Open our database. It is one file. Python creates it if it is missing.
db = sqlite3.connect("vendor_risk.db")

# Each file becomes one table. One table = one kind of thing.
files = {
    "vendor": "sample_data/vendors.csv",
    "document": "sample_data/documents.csv",
    "control": "sample_data/controls.csv",
    "reviewer": "sample_data/reviewers.csv",
}

for table, path in files.items():
    # Read the file. The first row holds the column names.
    with open(path, newline="") as f:
        rows = list(csv.reader(f))
    columns, data = rows[0], rows[1:]

    # Make a fresh table, then put every row into it.
    db.execute(f"DROP TABLE IF EXISTS {table}")
    db.execute(f"CREATE TABLE {table} ({', '.join(columns)})")
    marks = ", ".join("?" for _ in columns)
    db.executemany(f"INSERT INTO {table} VALUES ({marks})", data)
    print(f"{table}: {len(data)} rows loaded")

db.commit()  # Save.

# Show the vendors, so we can see that it worked.
print("\nOur vendors:")
for name, sensitivity in db.execute("SELECT name, data_sensitivity FROM vendor"):
    print(f"  {name} (data sensitivity: {sensitivity})")

db.close()

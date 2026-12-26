# STEP 6: the AI checks every rule for every company, and we save what it finds.
# This script never opens the answer key.

import json
import sqlite3
import time

import ai_check

db = sqlite3.connect("vendor_risk.db")
companies = [row[0] for row in db.execute("SELECT vendor_id FROM vendor ORDER BY vendor_id")]
rules = [row[0] for row in db.execute("SELECT control_id FROM control ORDER BY control_id")]


def check(job):
    company, rule_id = job
    rule, papers = ai_check.get_rule_and_papers(company, rule_id)
    answer = json.loads("".join(ai_check.ask_ai(rule, papers)))
    real = "yes" if ai_check.quote_is_real(answer, papers) else "no"
    return (company, rule_id, answer["status"], answer["document_id"],
            answer["quote"], real, answer["reason"])


start = time.time()
jobs = [(c, r) for c in companies for r in rules]
findings = []
for job in jobs:
    finding = check(job)
    findings.append(finding)
    print(f"{len(findings):2}/{len(jobs)}  {finding[0]} {finding[1]}  {finding[2]}", flush=True)

# Save only when all checks are finished.
db.execute("DROP TABLE IF EXISTS risk")
db.execute("CREATE TABLE risk (vendor_id, control_id, status, document_id, quote, quote_is_real, reason)")
db.executemany("INSERT INTO risk VALUES (?, ?, ?, ?, ?, ?, ?)", findings)
db.commit()
db.close()
print(f"\nSaved {len(findings)} findings in {time.time() - start:.0f} seconds")

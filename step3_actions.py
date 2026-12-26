# STEP 3: the actions and their rules. This is the "guard".
# In Palantir, these are "action types" in the Ontology.

import sqlite3
from datetime import datetime

from rules import score_and_path


def write_down(db, person, action, vendor_id, result, reason):
    """Save who did what, when, and why. Refused tries are saved too."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    db.execute("INSERT INTO audit VALUES (?, ?, ?, ?, ?, ?)",
               (now, person, action, vendor_id, result, reason))
    db.commit()
    print(f"{person} -> {action} {vendor_id}: {result}. {reason}")


def get_role(db, person):
    row = db.execute("SELECT role FROM reviewer WHERE name = ?", (person,)).fetchone()
    return row[0] if row else None


def was_checked(db, vendor_id):
    return db.execute("SELECT 1 FROM risk WHERE vendor_id = ?", (vendor_id,)).fetchone()


def has_serious_problem(db, vendor_id):
    """Serious = a critical rule is broken, or the risk score is 40 or more."""
    score, path = score_and_path(db, vendor_id)
    return path == "ESCALATE"


# ACTION 1: approve the company.
def approve(db, person, vendor_id, reason):
    if get_role(db, person) is None:
        result, note = "REFUSED", "We do not know this person."
    elif not reason:
        result, note = "REFUSED", "You must give a reason."
    elif not was_checked(db, vendor_id):
        result, note = "REFUSED", "This company has not been checked yet."
    elif has_serious_problem(db, vendor_id) and get_role(db, person) != "Risk Manager":
        result, note = "REFUSED", "Serious problem. Only a manager can approve."
    else:
        result, note = "DONE", reason
    write_down(db, person, "approve", vendor_id, result, note)
    return result


# ACTION 2: ask for more proof.
def ask_for_proof(db, person, vendor_id, control_id):
    rule = db.execute("SELECT name FROM control WHERE control_id = ?", (control_id,)).fetchone()
    if get_role(db, person) is None:
        result, note = "REFUSED", "We do not know this person."
    elif rule is None:
        result, note = "REFUSED", "You must say what is missing."
    else:
        result, note = "DONE", f"Missing proof: {rule[0]}"
    write_down(db, person, "ask for proof", vendor_id, result, note)
    return result


# ACTION 3: send to a manager.
def send_to_manager(db, person, vendor_id, reason):
    if get_role(db, person) is None:
        result, note = "REFUSED", "We do not know this person."
    elif not reason:
        result, note = "REFUSED", "You must give a reason."
    else:
        result, note = "DONE", reason
    write_down(db, person, "send to manager", vendor_id, result, note)
    return result


# This part runs only when we run this file by itself. It tries the actions.
if __name__ == "__main__":
    # Practice on a copy in memory, so this test never changes our real database.
    db = sqlite3.connect(":memory:")
    sqlite3.connect("vendor_risk.db").backup(db)

    # Two new tables: what we found, and what people did. Start them empty.
    db.execute("DROP TABLE IF EXISTS risk")
    db.execute("DROP TABLE IF EXISTS audit")
    db.execute("CREATE TABLE risk (vendor_id, control_id, status, quote_is_real)")
    db.execute("CREATE TABLE audit (time, person, action, vendor_id, result, reason)")

    # For this small test we type two findings by hand. Step 6 gets the real ones.
    db.execute("INSERT INTO risk VALUES ('V003', 'C02', 'NOT_MET', 'yes')")  # Harborlight, two-step login
    db.execute("INSERT INTO risk VALUES ('V004', 'C06', 'MISSING', 'no')")  # Tandem Ridge, recovery test
    db.commit()

    approve(db, "Demo Analyst", "V003", "Looks fine to me")
    send_to_manager(db, "Demo Analyst", "V003", "Audit found accounts without two-step login")
    ask_for_proof(db, "Demo Analyst", "V004", "C06")
    approve(db, "Demo Analyst", "V002", "Looks fine to me")

    count = db.execute("SELECT COUNT(*) FROM audit").fetchone()[0]
    print(f"\nWritten down: {count} actions")
    db.close()

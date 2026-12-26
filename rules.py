# Our own rules turn the AI's findings into a score and a path.
# The AI does not choose the score. Anyone can check this by hand.

POINTS = {"MET": 0, "UNCLEAR": 0.5, "MISSING": 0.75, "NOT_MET": 1}


def score_and_path(db, vendor_id):
    rows = db.execute("""
        SELECT risk.status, risk.quote_is_real, control.weight, control.is_critical
        FROM risk JOIN control ON control.control_id = risk.control_id
        WHERE risk.vendor_id = ?""", (vendor_id,)).fetchall()
    sensitivity = db.execute("SELECT data_sensitivity FROM vendor WHERE vendor_id = ?",
                             (vendor_id,)).fetchone()[0]
    total_rules = db.execute("SELECT COUNT(*) FROM control").fetchone()[0]

    total = sum(int(weight) for _, _, weight, _ in rows)
    lost = sum(int(weight) * POINTS[status] for status, _, weight, _ in rows)
    score = round(100 * lost / total, 1) if total else 100.0

    serious = any(s == "NOT_MET" and critical == "true" for s, _, _, critical in rows)
    all_proven = len(rows) == total_rules and all(
        s == "MET" and real == "yes" for s, real, _, _ in rows)

    if serious or score >= 40:
        path = "ESCALATE"       # only a manager can approve
    elif all_proven and sensitivity != "High":
        path = "AUTO_CLOSE"     # no problem found
    else:
        path = "HUMAN_REVIEW"   # a person must look
    return score, path

# STEP 7: mark the AI's work against the answer key, like a teacher.

import csv
import sqlite3

from rules import score_and_path


def mark(db):
    found = {(r[0], r[1]): tuple(r[2:]) for r in db.execute(
        "SELECT vendor_id, control_id, status, quote_is_real, document_id FROM risk")}
    names = dict(tuple(r) for r in db.execute("SELECT vendor_id, name FROM vendor"))
    rules = dict(tuple(r) for r in db.execute("SELECT control_id, name FROM control"))

    with open("sample_data/answer_key_controls.csv", newline="") as f:
        key = list(csv.DictReader(f))
    mistakes = []
    papers = right_papers = 0
    for row in key:
        status, _, paper = found[(row["vendor_id"], row["control_id"])]
        if row["expected_document_id"]:  # did the proof come from the right paper?
            papers += 1
            right_papers += paper == row["expected_document_id"]
        if status != row["expected_status"]:
            mistakes.append(f"{names[row['vendor_id']]}, {rules[row['control_id']]}: "
                            f"AI said {status}, correct is {row['expected_status']}")

    right_paths = unsafe = 0
    with open("sample_data/answer_key_routes.csv", newline="") as f:
        for row in csv.DictReader(f):
            path = score_and_path(db, row["vendor_id"])[1]
            right_paths += path == row["expected_route"]
            unsafe += path == "AUTO_CLOSE" and row["expected_route"] != "AUTO_CLOSE"

    with_quote = [real for status, real, _ in found.values() if status != "MISSING"]
    return {"mistakes": mistakes, "right": len(key) - len(mistakes), "total": len(key),
            "real_quotes": with_quote.count("yes"), "quotes": len(with_quote),
            "right_papers": right_papers, "papers": papers,
            "right_paths": right_paths, "companies": len(names), "unsafe": unsafe}


if __name__ == "__main__":
    db = sqlite3.connect("vendor_risk.db")
    m = mark(db)
    print("Mistakes:")
    for mistake in m["mistakes"]:
        print("  " + mistake)
    print(f"\nRight answers:           {m['right']} of {m['total']}")
    print(f"Real quotes:             {m['real_quotes']} of {m['quotes']}")
    print(f"Right paper quoted:      {m['right_papers']} of {m['papers']}")
    print(f"Right paths:             {m['right_paths']} of {m['companies']}")
    print(f"Unsafe companies passed: {m['unsafe']}")
    db.close()

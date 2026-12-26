# More exams, with new companies.
# second: we used its results to choose the final design.
# final:  written after that. We changed nothing because of it.
# Run one with: python3 more_exams.py final
import json
import sqlite3
import sys
import ai_check

db = sqlite3.connect("vendor_risk.db")
rules = dict(db.execute(
    "SELECT control_id, requirement || char(10) || 'HOW TO JUDGE: ' || how_to_judge FROM control"))
db.close()
name = sys.argv[1] if len(sys.argv) > 1 else "final"
with open(f"sample_data/{name}_exam.json") as f:
    exam = json.load(f)

right = total = 0
for company, data in exam.items():
    for rule_id, correct in data["answers"].items():
        answer = json.loads("".join(ai_check.ask_ai(rules[rule_id], data["papers"])))
        total += 1
        right += answer["status"] == correct
        if answer["status"] != correct:
            print(f"{company} {rule_id}: AI said {answer['status']}, correct is {correct}. {answer['reason']}")
print(f"{name} exam: {right} of {total}")

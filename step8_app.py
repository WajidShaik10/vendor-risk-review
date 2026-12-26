# STEP 8: the full app. A person sees what the AI found, and decides.
# It opens only on this Mac. Start with --fresh to clear old decisions.

import json
import sqlite3
import sys
from http.server import ThreadingHTTPServer

import step3_actions as actions
from rules import score_and_path
from step5_watch_ai import Page
from step7_mark import mark


def open_db():
    db = sqlite3.connect("vendor_risk.db")
    db.row_factory = sqlite3.Row
    return db


def rows(db, sql, *values):
    return [dict(row) for row in db.execute(sql, values)]


def everything(db):
    """All that the screen needs, in one go."""
    companies = rows(db, "SELECT * FROM vendor ORDER BY vendor_id")
    for company in companies:
        code = company["vendor_id"]
        company["score"], company["path"] = score_and_path(db, code)
        company["findings"] = rows(db, """
            SELECT control.control_id, control.name, control.requirement, control.is_critical,
                   risk.status, risk.document_id, risk.quote, risk.quote_is_real, risk.reason,
                   document.title AS paper
            FROM control
            JOIN risk ON risk.control_id = control.control_id
            LEFT JOIN document ON document.document_id = risk.document_id
            WHERE risk.vendor_id = ? ORDER BY control.control_id""", code)
        company["history"] = rows(
            db, "SELECT * FROM audit WHERE vendor_id = ? ORDER BY rowid DESC", code)
    return {"companies": companies, "people": rows(db, "SELECT name, role FROM reviewer"),
            "marks": mark(db)}


class App(Page):
    def do_GET(self):
        if self.path == "/":
            with open("app.html") as f:
                self.send(f.read(), "text/html")
        elif self.path == "/watch":
            with open("watch_ai.html") as f:
                self.send(f.read(), "text/html")
        elif self.path == "/everything":
            db = open_db()
            self.send(json.dumps(everything(db)), "application/json")
            db.close()
        else:
            super().do_GET()

    def do_POST(self):
        # Only our own page can send JSON here. The rules are checked in step 3's code.
        if self.path != "/act" or self.headers.get("Content-Type") != "application/json":
            self.send_error(400)
            return
        asked = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        person, company = asked["person"], asked["company"]
        db = sqlite3.connect("vendor_risk.db")
        if asked["action"] == "approve":
            actions.approve(db, person, company, asked["reason"].strip())
        elif asked["action"] == "ask":
            actions.ask_for_proof(db, person, company, asked["rule"])
        elif asked["action"] == "manager":
            actions.send_to_manager(db, person, company, asked["reason"].strip())
        last = db.execute("SELECT result, reason FROM audit ORDER BY rowid DESC LIMIT 1").fetchone()
        db.close()
        self.send(json.dumps({"result": last[0], "note": last[1]}), "application/json")


if __name__ == "__main__":
    db = sqlite3.connect("vendor_risk.db")
    if not db.execute("SELECT 1 FROM sqlite_master WHERE name = 'risk'").fetchone():
        sys.exit("No findings yet. Run step1_load_data.py, then step6_all_checks.py first.")
    if "--fresh" in sys.argv:
        db.execute("DROP TABLE IF EXISTS audit")
    db.execute("""CREATE TABLE IF NOT EXISTS audit
                  (time, person, action, vendor_id, result, reason)""")
    db.commit()
    db.close()
    print("Starting...", flush=True)
    server = ThreadingHTTPServer(("127.0.0.1", 8765), App)
    print("Ready. Open http://localhost:8765", flush=True)
    server.serve_forever()

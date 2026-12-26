# STEP 5: a page to watch the AI work. It opens only on this Mac.

import json
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import ai_check


class Page(BaseHTTPRequestHandler):
    def send(self, body, kind):
        self.send_response(200)
        self.send_header("Content-Type", kind + "; charset=utf-8")
        self.end_headers()
        self.wfile.write(body.encode())

    def do_GET(self):
        url = urlparse(self.path)
        asked = {k: v[0] for k, v in parse_qs(url.query).items()}

        if url.path == "/":
            with open("watch_ai.html") as f:
                self.send(f.read(), "text/html")

        elif url.path == "/lists":  # the companies and rules to choose from
            db = sqlite3.connect("vendor_risk.db")
            lists = {
                "companies": db.execute("SELECT vendor_id, name FROM vendor").fetchall(),
                "rules": db.execute("SELECT control_id, name FROM control").fetchall(),
            }
            db.close()
            self.send(json.dumps(lists), "application/json")

        elif url.path == "/input":  # what we will send to the AI
            rule, papers = ai_check.get_rule_and_papers(asked["company"], asked["rule"])
            self.send(json.dumps({
                "instructions": ai_check.INSTRUCTIONS,
                "rule": rule, "papers": papers}), "application/json")

        elif url.path == "/ask":  # ask the AI and pass on each word as it comes
            rule, papers = ai_check.get_rule_and_papers(asked["company"], asked["rule"])
            self.send_response(200)
            self.send_header("Content-Type", "application/x-ndjson")
            self.end_headers()
            text = ""
            try:
                for piece in ai_check.ask_ai(rule, papers):
                    text += piece
                    self.wfile.write((json.dumps({"piece": piece}) + "\n").encode())
                    self.wfile.flush()
                answer = json.loads(text)
                last = {"answer": answer, "real": ai_check.quote_is_real(answer, papers)}
            except (OSError, ValueError) as error:
                last = {"error": f"The AI did not answer. Is Ollama open? ({error})"}
            self.wfile.write((json.dumps(last) + "\n").encode())

        else:
            self.send_error(404)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    print("Starting...", flush=True)
    server = ThreadingHTTPServer(("127.0.0.1", 8765), Page)
    print("Ready. Open http://localhost:8765", flush=True)
    server.serve_forever()

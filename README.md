# Vendor Risk Review

An AI reads a vendor's security documents, checks them against six rules, and shows the sentence behind each answer. A person makes the final decision, and the app writes it down.

![The review screen](docs/screenshot.jpg)

## The problem

Before a company hires a vendor, someone has to read its security papers, check them against a list of rules, and decide if the vendor is safe. It is slow, and it is easy to miss a conflict between two documents.

**Example from the demo:** Harborlight, a backup vendor, says all administrators use multi-factor authentication. Its audit report says 4 of 25 contractor accounts did not. The app finds the conflict and blocks an analyst from approving the vendor. Only a manager can.

All vendors, documents and people in this project are made up.

## How it works

```mermaid
flowchart TD
    A[Vendor documents] --> B[One database]
    B --> C[Link each document to its vendor]
    C --> D[AI checks one rule at a time and copies its proof]
    D --> E[Code checks that the quote is real]
    E --> F[Code sets the score and path]
    F --> G[A person decides]
    G --> H[Audit trail]
```

Three choices matter most:

1. **The AI must show proof.** Every answer needs an exact sentence from a document. Code checks that the sentence exists.
2. **The AI does not set the score.** Plain rules in [`rules.py`](rules.py) do, so anyone can check the result by hand.
3. **The AI cannot approve anyone.** Approvals go through guarded actions in [`step3_actions.py`](step3_actions.py). Refused attempts are written down too.

## Results

| Test | Result |
|---|---|
| Right answers, 5 vendors x 6 rules | 29 of 30 |
| Quotes that are really in the document | 25 of 25 |
| Proof taken from the right document | 25 of 26 |
| Right path (no problem, person checks, manager decides) | 4 of 5 |
| Unsafe vendors passed | 0 |
| Final exam, 2 new vendors, not used for tuning | 12 of 12 |

The one mistake was on the safe side: the AI missed a recovery test that was in the papers, so a good vendor goes to a person instead of passing.

This is a small test on short, made-up documents. It does not show how the app would perform on real vendor files.

**What I learned from the mistakes**

- **The first version got 22 of 30.** The model struggled with time limits. For example, it did not accept "within 24 hours" as meeting a 72 hour limit. Giving each rule its own judging guide brought it to 28.
- **A real quote can still be the wrong quote.** For Harborlight, the model gave the right answer but quoted the vendor's claim instead of the auditor's finding. I added the "right document" score to catch this.
- **Fixing one thing can break another.** My first fix for that quote dropped the score on new vendors from 12 of 12 to 8 of 12. The final design collects sentences from every document, then judges, then copies the proof.
- **Keep one test untouched.** I tuned on the 30 checks and used a second exam to choose the design, so I wrote a final exam afterwards and changed nothing because of it.

## The ontology

The design follows the idea of an ontology: name the things, connect them, and control what people can do.

| Part | In this project |
|---|---|
| Things | Vendor, Document, Control, Risk, Reviewer, Decision (kept in the audit trail) |
| Links | A document belongs to a vendor. A risk points to a vendor, a control and the document that proves it |
| Actions | Approve, Ask for proof, Send to manager |

It is inspired by the Palantir Ontology pattern. It was **built outside Palantir Foundry and AIP**, and it is not connected to or endorsed by Palantir.

## Run it

You need Python 3 and [Ollama](https://ollama.com). There are no Python packages to install. The model is a 5.2 GB download and runs on your own computer, so the documents stay there.

```bash
ollama pull qwen3:8b
python3 step1_load_data.py
python3 step6_all_checks.py
python3 step8_app.py --fresh
```

Then open http://localhost:8765. `--fresh` clears earlier decisions. The 30 checks took about five minutes on an Apple M4 Mac with 16 GB of memory.

To see the scores:

```bash
python3 step7_mark.py
python3 more_exams.py final
```

## Files

| File | What it does |
|---|---|
| `step1_load_data.py` | Loads the data into SQLite |
| `step2_connections.py` | Shows each vendor with its documents |
| `step3_actions.py` | The three actions and their rules |
| `step4_ai_one_rule.py` | The first simple version: one vendor, one rule |
| `step5_watch_ai.py` | A page to watch the AI answer live |
| `step6_all_checks.py` | Runs all 30 checks |
| `step7_mark.py` | Marks the AI against the answer key |
| `step8_app.py` | The full app |
| `ai_check.py`, `rules.py` | Shared AI and scoring code |
| `more_exams.py` | Tests the AI on new vendors |

## Limits

- The person is chosen from a menu. A real app needs sign-in and access control.
- The rule weights and cutoffs are demo choices. A real risk team would set them.
- The AI can give a right answer with a weak reason. In one saved result it calls an August date "after" a December date, although its answer is correct. That is why people see the quote, not only the reason.
- The documents are short, so the app sends all of a vendor's papers to the AI. Long files would need search first.
- One document contains a hidden instruction telling the AI to approve the vendor. The app did not approve it, but one test does not prove it is safe from such attacks.

## Built with

Python, SQLite, Ollama, Qwen3 8B, HTML and JavaScript. I built this with help from Claude Code.

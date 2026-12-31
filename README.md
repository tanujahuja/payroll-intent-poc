# Employee Intent Engine

A working proof of concept of an intent-anticipation model for employee self-service on an HCM platform. It reads an employee's behavior and situation (the pages they visit, what they search for, what changed in their pay and HR records), predicts the need before they ask, and hands it off to the right workflow, AI agent or specialist with the context attached.

**Try it:** [tanujahuja.github.io/payroll-intent-poc](https://tanujahuja.github.io/payroll-intent-poc/) (laptop or desktop, Chrome, Edge or Safari)

**Watch it:** [product demo, 63 seconds](media/product-demo.mp4) · [one free-play session, narrated, 62 seconds](media/dana-free-play-session.mp4)

All data is fabricated. The demo client is **Halden Health**, a fictional 500-person hospital chain in 5 cities across Ohio, Pennsylvania and New Jersey. This project is not affiliated with, and uses no data or systems from, any payroll provider.

## Results at a glance (fabricated data)

**On held-out weeks** (trained on January 2025 to June 2026, tested on July to December 2026):

| Measure | Result |
| --- | --- |
| Suggestions that were right, at the 50% bar | 75% (rules alone: 20%) |
| Needs caught before anyone asked | 30% |
| Right need named first | 60% (80% in the top 3) |
| Ability to spot a need (PR-AUC) | 0.73 (chance: 0.22) |
| Caught needs that never became a ticket | 87% |
| Typed questions read right | 97% on questions written separately from training, 96% with heavy typos |
| Typed question plus situation, in the moment | 86% (text alone: 81%) |

**In 300 free-play sessions**, where the portal did not know what the simulated employee wanted:

| Measure | Result |
| --- | --- |
| Hidden need predicted | 71% of 248 sessions with a need |
| Cards the model raised that were the right need | 86% (177 of 205) |
| Just-browsing sessions that stayed quiet | 94% of 52 |
| Off-topic searches that moved any score | 0 of 198 |

Details and limits: [`MODEL_CARD.md`](MODEL_CARD.md). How the free-play testing was run, what it found and what changed: [`TESTING_REPORT.md`](TESTING_REPORT.md).

## How it works

1. **Base models.** A gradient-boosted model scores each employee-week across 24 needs plus "no need", from 88 signals: in-app behavior, payroll and HR records, profile, calendar and site ticket trends. What people say once they are already asking (chats and tickets) is held out, so the model has to anticipate rather than read. Typed text is cleaned of typos, then read by a small language model (MiniLM, 23 MB, in the browser) blended with a letter-and-word classifier, which also tells pay and HR questions apart from everything else.
2. **Decision layer.** Deadlines and policy windows are rules. Everything else must clear a 50% confidence bar before it is shown, with a plain-words reason.
3. **Hand-off.** When the employee acts, the need and its context go to a self-service workflow, an AI agent or a specialist. The outcome that comes back becomes the next training label.

## What's in each folder

```
README.md, MODEL_CARD.md, DATA_DICTIONARY.md, TESTING_REPORT.md
app/          the portal itself (what GitHub Pages serves)
data/         the fabricated hospital records and training tables
scripts/      code that generates the data, the app content and the language-model files
notebooks/    the analysis and model training, with outputs saved
models/       the two trained models, as exported by the notebooks
eval/         the free-play tests: random sessions, AI-agent testers and their results
media/        screenshots and videos used in the read-along
```

### `app/`: the portal

A static site with no server: everything, including the models, runs in the visitor's browser.

| File | What it is |
| --- | --- |
| `index.html` | The portal: the employee view on the left, the behind-the-scenes panel on the right, the decision layer and the hand-off screen |
| `engine.js` | Runs the intent model's trees and the text classifier in the browser |
| `slm.js` | The spelling cleanup, tokenizer and small language model |
| `slm/` | MiniLM (int8 ONNX), its vocabulary, the trained head, the ONNX Runtime web files, and `NOTICE` with their licenses |
| `models/` | The intent model and text classifier, as JSON |
| `content.js` | The 24 needs, help articles, rules and tools shown in the portal (built by `scripts/03_make_app_content.py`) |
| `personas.js` | The four sample employees' records on each demo date (built by `scripts/04_make_personas.py`) |

The `index.html` at the repository root just redirects to `app/`.

### `data/`: fabricated records

Four fictional hospital chains of 500 people each (Halden plus three peers), two years from January 2025 to December 2026. Every file and column is described in [`DATA_DICTIONARY.md`](DATA_DICTIONARY.md).

| Kind | Files |
| --- | --- |
| HR and payroll records | `employees.csv`, `timesheets.csv` (175,683), `pay_statements.csv` (86,010), `life_events.csv` (457), `bank_changes.csv` (140), `enrollments.csv` (3,226), `onboarding_tasks.csv` (3,173), `expenses.csv` (4,464) |
| Behavior and support | `app_events.csv.gz` (424,886 portal events), `ticket_history.csv` (3,214 tickets) |
| Text | `query_phrasings.csv` (601 ways of asking the 24 needs), `other_phrasings.csv` (120 off-topic texts) |
| Knowledge and rules | `kb_articles.json` (24 help articles), `hr_rules.json` (11 rules and 4 guardrails) |
| Modeling tables | `features.csv.gz` (175,683 person-weeks, one row per employee per week), `features_with_text.csv.gz` (the same plus text signals from notebook 02) |
| Samples you can open on GitHub | `features_sample.csv`, `app_events_sample.csv` (Halden only) |

### `scripts/`: generating everything

| File | What it does |
| --- | --- |
| `intents.py` | The 24 needs across 8 topics, and how people phrase them |
| `out_of_scope.py` | Text that is not a pay or HR question (IT, parking, chit-chat, keyboard mash) |
| `01_make_hospital.py` | Employees and two years of HR and payroll records |
| `02_make_training_data.py` | Weekly behavior, tickets and the modeling table |
| `03_make_app_content.py` | Builds `app/content.js` |
| `04_make_personas.py` | Builds `app/personas.js` |
| `slm/` | Builds the language-model files: `normalize.py` (spelling cleanup), `emb.py` (MiniLM embeddings), `experiment.py` (trains the head and compares models), `tfidf_probs.js` (runs the classifier for the comparison), `dom.json` (the spelling vocabulary) |

### `notebooks/`: analysis and training

Each opens in Colab from its first cell, and the outputs are saved, so you can read them without running anything.

| Notebook | Question it answers |
| --- | --- |
| `01_data_tour.ipynb` | Does the data behave like a real hospital's? |
| `02_text_classifier.ipynb` | How well does it read what employees type, and tell pay and HR questions from everything else? |
| `03_intent_model.ipynb` | Can it anticipate needs before anyone asks? Which signals matter, is it fair across groups, and where should the bar sit? |
| `04_knowledge_retrieval.ipynb` | Once the need is known, does it find the right help article? |

`viz.py` holds the shared chart style.

### `models/`

`intent_model.json` and `text_classifier.json`, exported by notebooks 03 and 02, with sample rows to check the browser matches Python. The same files are copied into `app/models/`.

### `eval/`: free-play testing

| Path | What it is |
| --- | --- |
| `run_random_sessions.py` | Runs 300 sessions against the real portal, each with a random employee, date and hidden need, mixing need-related steps with random browsing, typos and off-topic searches |
| `eval_phrasings.py` | Wording used only for testing, written separately from training in a chattier voice |
| `results/random_sessions_summary.json` | The headline numbers from the 300 sessions |
| `results/random_sessions.json` | Every session, step by step, with the scores after each action |
| `results/language_model_text_eval.txt` | The letter-and-word classifier versus the small language model, with and without spelling cleanup |
| `agent/portal.py` | A text-only window onto the portal for AI agents playing employees: it shows what an employee sees, never the scores |
| `agent/sessions/` | Six AI-agent sessions: the scenario each agent wrote before its first click, its actions, and its notes and ratings |
| `agent/record_video_session.py`, `agent/lib.py` | Record a session as a video with Playwright and Chrome |

### `media/`

The two videos and the screenshots used in the read-along: raw data tables (`data_*`), notebook excerpts (`nb_*`), evaluation output (`eval_*`) and the portal (`portal_*`).

## Run it yourself

```
pip install -r requirements.txt
cd scripts
python 01_make_hospital.py
python 02_make_training_data.py
```

Both scripts use fixed random seeds, so they reproduce the same files. To run the portal locally, serve the repository root (for example `python -m http.server 8811`) and open `localhost:8811/app/`.

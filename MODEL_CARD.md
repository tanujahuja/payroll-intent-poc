# Model card

Two models and a knowledge layer power the prototype. All results come from **fabricated data** (see `DATA_DICTIONARY.md`), so they show the method, not real-world performance.

## 1. Text classifier

| | |
| --- | --- |
| **Purpose** | Read searches, chat messages and tickets; give probabilities over the 24 intents |
| **Model** | Logistic regression on word and word-pair TF-IDF plus 3- and 4-letter chunks (robust to typos) |
| **Trained on** | Training phrasings, each with 8 noisy variants, plus tickets opened before June 29, 2026 |
| **Tested on** | Held-out phrasings the model never saw, clean and with typing noise |
| **Result** | 71% right on the first guess, 87% in the top three; keyword matching gets 52% to 55% |
| **Confidence rule** | Answer directly at 50% or more (about 86% right); otherwise ask "Did you mean…" with the top three |
| **File** | `models/text_classifier.json` (runs in the browser) |
| **Notebook** | `02_text_classifier.ipynb` |

## 2. Intent model (anticipation)

| | |
| --- | --- |
| **Purpose** | Each week, predict which of 24 needs a person has, or none, **before they ask anyone** |
| **Model** | Gradient-boosted trees (scikit-learn HistGradientBoosting), 66 rounds, 25 classes |
| **Inputs** | 87 variables in 6 groups: profile, calendar, payroll and HR records, page visits and abandoned workflows, search text, site ticket trends. Chats and tickets are deliberately excluded. |
| **Trained on** | 125,370 person-weeks from four hospital clients, January 2025 to June 2026 |
| **Tested on** | 50,313 later person-weeks, July to December 2026 |
| **Spotting a need** | PR-AUC 0.72, against about 0.15 by chance |
| **At the 50% bar** | 61 recommendations per 1,000 person-weeks; 77% name the right need; 31% of all needs caught. Rules alone are right 19% of the time. |
| **Needs support would miss** | 87% of correctly caught needs belonged to people who never opened a ticket |
| **Calibration** | Predicted probabilities track actual rates closely |
| **Fairness check** | Precision 75% to 78% across night and day shifts, contractors and employees, part-time staff, people living in another state, and Halden against peer clients |
| **File** | `models/intent_model.json` (runs in the browser) |
| **Notebook** | `03_intent_model.ipynb` |

**What drives it:** in-app behavior shows *when* a need is live (removing it cuts PR-AUC by 0.29). Payroll and HR records show *which* need it is (each source is worth about 11 points on naming the need). Site ticket trends add nothing in this data.

**In the moment:** when someone chats or opens a ticket, the text classifier's probabilities are multiplied by the intent model's, with equal weight. This names the right need 86% of the time, against 64% for the text alone and 79% for the situation alone.

## 3. Knowledge and rules (not trained)

- **Knowledge base:** 24 Halden articles, one per intent. Finding the right article works best by blending intent and search: right first 67% of the time, in the top three 95%. Changing an article changes answers with no retraining. (`04_knowledge_retrieval.ipynb`)
- **Rules:** 11 business rules and 4 guardrails in `data/hr_rules.json`. Rules can add a recommendation below the model's bar when a deadline is certain.

## Guardrails

- No protected traits or health details as inputs. Marital status isn't stored; only the event of a recent marriage, because it opens a benefits window.
- No financial advice: the 401(k) explainer shows differences and the person's own numbers, never a recommendation.
- At most one proactive email or notification a week; the in-app panel can show more.
- Nothing changes pay, bank or tax details unless the employee completes the step or payroll approves it.

## Limits

- **Fabricated data.** Needs are generated from known rules, and behavior follows needs by design, so real accuracy would be lower. It must be measured in a beta with a control group.
- **Labels.** Here the true need is known. In production, labels would come from resolved tickets, finished self-service tasks and agent notes, which are noisier and arrive late.
- **Thin needs.** Marriage, new child, direct deposit setup and bank changes have under 120 training examples each, even across four clients.
- **Text.** The phrasings were written for this demo. Real search and chat text is messier; production would train on real logs and track accuracy by month.
- **Drift.** Behavior shifts by season and year. Production would retrain regularly and watch calibration.

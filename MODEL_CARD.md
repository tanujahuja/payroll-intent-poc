# Model card

Two trained models, a small language model and a layer of knowledge and rules power the Employee Intent Engine. All results come from **fabricated data** (see `DATA_DICTIONARY.md`), so they show the method, not real-world performance.

## 1. Intent model (anticipation)

| | |
| --- | --- |
| **Purpose** | Each week, predict which of 24 needs a person has, or none, **before they ask anyone** |
| **Model** | Gradient-boosted trees (scikit-learn HistGradientBoosting), 85 rounds, 25 classes |
| **Inputs** | 88 signals: profile, calendar, payroll and HR records, page visits and abandoned workflows, search text, site ticket trends. Chats and tickets (26 "asking" signals) are deliberately held out. |
| **Trained on** | 125,370 person-weeks from four hospital clients, January 2025 to June 2026 |
| **Tested on** | 50,313 later person-weeks, July to December 2026 (22.4% of them with a need) |
| **Spotting a need** | PR-AUC 0.73, against 0.22 by chance |
| **At the 50% bar** | 89 suggestions per 1,000 person-weeks; 75% name the right need; 30% of all needs caught. Rules alone are right 20% of the time. |
| **Naming the need** | Right need first in 60% of weeks with a need, in the top three in 80% |
| **Needs support would miss** | 87% of correctly caught needs belonged to people who never opened a ticket |
| **Fairness check** | Precision 66% to 76% across night and day shifts, contractors and employees, part-time staff, people living in another state, new hires, and Halden against peer clients; lowest for new hires |
| **File** | `app/models/intent_model.json` (runs in the browser) |
| **Notebook** | `notebooks/03_intent_model.ipynb` |

**What drives it:** in-app behavior shows *when* a need is live (removing it cuts PR-AUC by 0.27). Payroll and HR records show *which* need it is (removing them cuts PR-AUC by 0.03 and the right-need rate by 9 points). Profile, calendar and site ticket trends add almost nothing on their own in this data.

**Choosing the bar:** at 30% instead of 50%, the model would catch 39% of needs, but only 62% of its suggestions would be right. The 50% bar keeps the panel quiet unless it is fairly sure.

## 2. Reading typed text

Searches and assistant questions go through three steps, all in the browser:

1. **Spelling cleanup** (`app/slm.js`): collapses repeated letters, matches misspelled words to known ones ("seleryy" to "salary") and drops keyboard mash.
2. **Letter-and-word classifier:** logistic regression on word and word-pair TF-IDF plus 3- and 4-letter chunks, with a 25th class for text that is not a payroll or HR question. File: `app/models/text_classifier.json`. Notebook: `notebooks/02_text_classifier.ipynb`.
3. **Small language model:** MiniLM (all-MiniLM-L6-v2, int8 ONNX, 23 MB) turns the text into an embedding, and a logistic regression head reads it. Files: `app/slm/`. Built by `scripts/slm/`.

The two models are blended: the off-topic score is 75% language model and 25% classifier; the need scores are 50/50. Text counts as off-topic when the blended off-topic score is 50% or more, or when no need reaches 20% and no topic reaches 25%. **Off-topic text never changes the anticipation scores.**

| Test set (written separately from training, in a different voice) | Classifier alone | Classifier + language model + cleanup |
| --- | --- | --- |
| Right need | 94% | 97% |
| Right need, with heavy typos | 91% | 96% |
| Off-topic text caught | 93% to 96% | 96% |

Source: `eval/results/language_model_text_eval.txt`.

**In the moment:** when someone types, the text reading is combined with the intent model's view of their situation. On test weeks where someone chatted or opened a ticket, this names the right need 86% of the time, against 81% for text alone and 70% for the situation alone.

## 3. Knowledge and rules (not trained)

- **Knowledge base:** 24 Halden articles, one per need. Predicting the need first finds the right article first 85% of the time, against 62% for searching the knowledge base directly; blending the two puts it in the top three 96% of the time. Changing an article changes answers with no retraining. (`notebooks/04_knowledge_retrieval.ipynb`)
- **Rules:** 11 business rules (deadlines, effective dates, eligibility) and 4 guardrails in `data/hr_rules.json`. Deadline rules can show a card below the model's bar, because a deadline should never depend on a guess.

## Free play (300 random sessions)

`eval/run_random_sessions.py` runs 300 sessions against the real portal: a random employee and date, a hidden need chosen at random (or none in about 1 in 5 sessions), and 4 to 10 actions mixing need-related steps with random browsing, typos and off-topic searches. Results are in `eval/results/`.

| Measure | Result |
| --- | --- |
| Hidden need predicted | 71% of 248 sessions with a need (89% of 63 where the need fit the person's situation, 65% of 185 where it didn't) |
| Cards the model raised that were the right need | 86% (177 of 205) |
| Sessions with a wrong suggestion | 10% |
| Just-browsing sessions that stayed quiet | 94% of 52 |
| Typical actions before it predicted | 2 |
| Off-topic searches that moved any score | 0 of 198 |
| Assistant answered the hidden need when asked | 96% of 81 |

## Guardrails

- No protected traits or health details as inputs. Marital status isn't stored; only the event of a recent marriage, because it opens a benefits window.
- No financial advice: the 401(k) explainer shows differences and the person's own numbers, never a recommendation.
- At most one proactive email or notification a week; the in-app panel can show more.
- Nothing changes pay, bank or tax details unless the employee completes the step or payroll approves it.

## Limits

- **Fabricated data.** Needs are generated from known rules, and behavior follows needs by design, so real accuracy would be lower. It must be measured in a pilot with a holdout group.
- **Labels.** Here the true need is known. In production, labels would come from the outcomes hand-offs report back (resolved tickets, finished self-service tasks, agent notes), which are noisier and arrive late.
- **Thin needs.** Marriage, new child, direct deposit setup and bank changes have few training examples, even across four clients.
- **Text.** The phrasings were written for this demo. Real search and chat text is messier; production would train on real logs and track accuracy by month.
- **Drift.** Behavior shifts by season and year. Production would retrain regularly and watch calibration.

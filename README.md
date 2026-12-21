# payroll-intent-poc

HCM POC leveraging intent signals to anticipate employee self-service action.

## Employee intent anticipation: a prototype

A personal prototype of an **intent anticipation model for employee self-service** in a payroll and HR portal. It predicts what an employee is trying to do from their behavior and situation, then points them to the right answer or existing tool before they have to search, ask or open a ticket.

All data is fabricated. The demo client is **Halden Health**, a fictional 500-person hospital chain in 5 cities across Ohio, Pennsylvania and New Jersey. This project is not affiliated with, and uses no data or systems from, any payroll provider.

## Status

| Phase | What | Status |
| --- | --- | --- |
| 1 | Product spec: intents, personas, journey map, rules, metrics | Done |
| 2 | Fabricated hospital records and training data | Done |
| 3 | Notebooks: data tour, text classifier, intent model, knowledge retrieval | Done |
| 4 | The portal app with recommendations, tools and the behind-the-scenes log | Done |
| 5 | Deploy, case study and walkthrough | Next |

## Repository

```
data/               fabricated records and training data (see DATA_DICTIONARY.md)
scripts/
  intents.py        24 intents across 8 domains, with how people phrase them
  01_make_hospital.py        step 2: employees and two years of records
  02_make_training_data.py   step 3: weekly behavior, tickets and the modeling table
  03_make_app_content.py     builds app/content.js from the intent catalog and knowledge base
  04_make_personas.py        builds app/personas.js: the four demo employees' records on each demo date
models/             exported models that run in the browser
notebooks/
  01_data_tour.ipynb            does the data behave like a real hospital's?
  02_text_classifier.ipynb      reading what employees type
  03_intent_model.ipynb         anticipating needs before anyone asks
  04_knowledge_retrieval.ipynb  answering from the client's own content
app/                the employee portal (static: index.html, engine.js, content.js, personas.js, models/)
```

## Recreate the data

```
pip install pandas numpy
cd scripts
python 01_make_hospital.py
python 02_make_training_data.py
```

Both scripts use fixed random seeds, so they reproduce the same files.

## Results at a glance (fabricated data)

- **Anticipation:** spots weeks with a need at a PR-AUC of 0.72 against 0.15 by chance. At the 50% bar, 77% of recommendations name the right need, against 19% for hand-written rules.
- **Needs support never sees:** 87% of correctly caught needs belonged to people who never opened a ticket.
- **In the moment:** combining what someone types with their situation names the need 86% of the time, against 64% for text alone.

Details and limits: `MODEL_CARD.md`.

## Three layers

1. **Trained models:** a text classifier for what people type, and an intent model that combines behavior, profile, calendar, location and ticket history.
2. **Retrieved knowledge:** the client's own knowledge base writes the answer. It is never trained into the model, so policies stay current.
3. **Rules:** deadlines, eligibility and guardrails decide what is allowed and when.

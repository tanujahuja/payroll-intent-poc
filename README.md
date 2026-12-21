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
| 3 | Notebooks: data tour, text classifier, intent model, knowledge retrieval | Next |
| 4 | The portal app with recommendations and the behind-the-scenes log | |
| 5 | Deploy, case study and walkthrough | |

## Repository

```
data/               fabricated records and training data (see DATA_DICTIONARY.md)
scripts/
  intents.py        24 intents across 8 domains, with how people phrase them
  01_make_hospital.py        step 2: employees and two years of records
  02_make_training_data.py   step 3: weekly behavior, tickets and the modeling table
notebooks/          Phase 3
app/                Phase 4
```

## Recreate the data

```
pip install pandas numpy
cd scripts
python 01_make_hospital.py
python 02_make_training_data.py
```

Both scripts use fixed random seeds, so they reproduce the same files.

## Three layers

1. **Trained models:** a text classifier for what people type, and an intent model that combines behavior, profile, calendar, location and ticket history.
2. **Retrieved knowledge:** the client's own knowledge base writes the answer. It is never trained into the model, so policies stay current.
3. **Rules:** deadlines, eligibility and guardrails decide what is allowed and when.

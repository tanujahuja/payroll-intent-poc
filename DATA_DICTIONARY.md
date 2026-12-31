# Data dictionary

All data is fabricated. It describes **Halden Health**, a fictional 500-person hospital chain in Ohio, Pennsylvania and New Jersey, and three fictional **peer hospital clients** of the same size in the same states. Halden is the demo client. The peers exist only to add training data: one 500-person client produces too few examples of rarer needs to train a model, and a real platform would train across many clients while keeping each client's knowledge base and rules separate.

Period covered: 104 weeks, from December 30, 2024 to December 27, 2026. Pay is biweekly, on Fridays.

Tax and premium figures are simplified approximations for the demo, not tax guidance.

## Files at a glance

| File | Rows | One row is | Made by |
| --- | --- | --- | --- |
| `employees.csv` | 2,000 | a person | step 2 |
| `timesheets.csv` | 175,683 | a person-week | step 2 |
| `pay_statements.csv` | 86,010 | a person-payday | step 2 |
| `life_events.csv` | 457 | a marriage, birth or adoption, move, or dependent removed | step 2 |
| `bank_changes.csv` | 140 | a direct deposit change | step 2 |
| `enrollments.csv` | 3,226 | a person's open enrollment for one plan year | step 2 |
| `onboarding_tasks.csv` | 3,173 | a new hire task | step 2 |
| `expenses.csv` | 4,464 | an expense | step 2 |
| `kb_articles.json` | 24 | a knowledge base article (one per intent) | step 2 |
| `hr_rules.json` | 15 | a business rule or guardrail | step 2 |
| `query_phrasings.csv` | 601 (455 train, 146 test) | a way of phrasing an intent | step 3 |
| `other_phrasings.csv` | 120 (90 train, 30 test) | text that is not a payroll or HR question (IT, parking, chit-chat, keyboard mash) | step 3 |
| `app_events.csv.gz` | 424,886 | an event in the portal | step 3 |
| `ticket_history.csv` | 3,214 | a support ticket | step 3 |
| `features.csv.gz` | 175,683 | a person-week, with every model variable and the label | step 3 |
| `features_sample.csv`, `app_events_sample.csv` | 1,500 and 2,000 | Halden-only samples you can open on GitHub | step 3 |
| `features_with_text.csv.gz` | 175,683 | the modeling table plus 48 text variables | notebook 02 |

## Records (step 2)

### employees.csv

| Column | Meaning |
| --- | --- |
| `client_id`, `client_name` | C01 is Halden Health; C02 to C04 are peer clients |
| `employee_id` | Halden ids start with E; peers with A, B or C |
| `first_name`, `last_initial` | Filled only for the four demo personas |
| `city`, `work_state` | Where they work |
| `home_state` | Where they live. Many Philadelphia staff live in New Jersey |
| `role_family`, `job_title` | Nursing, Technician, Clerical or Contractor, and title |
| `worker_type` | Employee or Contractor |
| `part_time` | 1 if part-time |
| `shift` | Day, Evening or Night |
| `hire_date` | About 1 in 3 people were hired during the two years |
| `hourly_rate` | Base rate in dollars |
| `enrolled_401k`, `contribution_type`, `contribution_pct` | Retirement setup |
| `medical_plan`, `dependents_at_start` | PPO, HDHP or Waived; contractors are not eligible |
| `pto_balance_start_hours` | Time-off balance at the start |
| `floats_between_sites` | 1 if they travel between sites (and claim mileage) |

### Other records

| File | Key columns |
| --- | --- |
| `timesheets.csv` | `scheduled_hours`, `overtime_hours`, `night_hours`, `evening_hours`, `missed_punches`, `missed_punches_fixed_same_week` |
| `pay_statements.csv` | `gross_pay`, `medical_premium`, `k401_pretax`, `k401_roth`, `federal_tax_and_fica`, `state_tax`, `local_tax` (Philadelphia wage tax), `net_pay`, and `differential_hours_unpaid` (night or evening hours that missed their differential: a pay error) |
| `life_events.csv` | `event_type`, `event_date`, `new_state` (for moves), `records_updated_date` (when dependents or records were updated; blank if never) |
| `enrollments.csv` | `plan_year`, `started_date`, `completed_date`, `stalled_at_step` ("Retirement contribution type" when they got stuck there) |
| `onboarding_tasks.csv` | `task` (Form I-9, Form W-4, Direct deposit, Policy acknowledgments, Benefits enrollment), `due_date`, `completed_date` |
| `expenses.csv` | `expense_type`, `incurred_date`, `amount`, `submitted_date` (blank if never submitted) |
| `bank_changes.csv` | `change_date` |

### Knowledge base and rules

- `kb_articles.json`: one article per intent, with the client-specific note (such as "Night differential is $4.00 an hour") and the tool it points to. **Retrieved at answer time, never used to train the model.**
- `hr_rules.json`: 11 business rules (deadlines, effective dates, eligibility) and 4 guardrails. **Applied as rules, never trained.** Their deadlines also show up as variables, such as `open_enrollment_days_left`.

## Training data (step 3)

### query_phrasings.csv

How employees type each of the 24 intents. `split` is `train` or `test`. **The split is by phrasing**, so the text classifier is tested on wording it never saw. Text in `app_events` follows the same split by time: weeks before June 29, 2026 use training phrasings only, later weeks use held-out phrasings only. Typing noise (dropped words, typos) is added, and tickets wrap phrasings in varied sentences.

### app_events.csv.gz

| Column | Meaning |
| --- | --- |
| `timestamp`, `week_start` | When it happened |
| `event_type` | login, page_view, search, article_open, workflow_start, workflow_complete, workflow_abandon, chat, ticket_open |
| `domain`, `page` | Which of the 8 domains and which page or tool |
| `text` | What they typed, for searches, chats and tickets |
| `workflow_step` | Where they stopped, for abandoned workflows |

### ticket_history.csv

`opened_at`, `city`, `role_family`, `text`, `category` (the need, as resolved by the agent), `domain`, `resolution_hours`, `resolved_how`, `satisfaction` (1 to 5).

### features.csv.gz: the modeling table

One row per person-week. **Label:** `need`, one of the 24 intents or `none`. Also `outcome` (self_service, ticket, unresolved or no_need, for analysis only) and `split`: weeks before June 29, 2026 train the model; later weeks test it, so the test is in the future relative to training.

**Not used as model inputs:** `client_id`, `employee_id`, `week_start`, `city`, `need`, `outcome`, `split`.

#### Model variables

| Group | Variable | Meaning |
| --- | --- | --- |
| **Profile** | `tenure_weeks` | Weeks since hire |
| | `new_hire` | Hired in the last 30 days |
| | `contractor`, `part_time` | Worker type |
| | `shift_night`, `shift_evening` | Shift |
| | `role_nursing`, `role_technician`, `role_clerical`, `role_contractor` | Role family |
| | `lives_other_state`, `works_philadelphia` | Geography: lives and works in different states; subject to Philadelphia wage tax |
| | `floats_between_sites` | Travels between sites |
| | `enrolled_401k` | In the retirement plan |
| **Calendar** | `month`, `days_to_payday`, `payday_this_week` | Time of year and pay cycle |
| | `open_enrollment_days_left` | Days left in November's open enrollment (0 outside it) |
| | `w2_season`, `december` | Tax-form season (January to mid-February) and year end |
| **Pay** | `net_pay_change_pct` | Change in net pay from the previous paycheck, in percent |
| | `differential_hours_unpaid` | Night or evening hours missing their differential on the latest statement |
| | `new_statement_this_week` | A new pay statement arrived this week |
| **Time** | `overtime_hours`, `missed_punches_open` | Overtime this week; missed clock-ins or clock-outs not yet fixed |
| **Benefits** | `enrollment_incomplete`, `enrollment_stalled_retirement` | Open enrollment not finished; stalled at the retirement step |
| **Life events** | `life_event_days_ago`, `life_event_marriage`, `life_event_child` | A recent marriage, birth or adoption, and how long ago |
| | `dependent_update_pending` | Within the 30-day window and dependents not yet updated |
| | `moved_recently`, `moved_to_other_state` | Moved in the last 3 weeks; to another state |
| **Onboarding and banking** | `onboarding_tasks_open`, `direct_deposit_missing` | New hire tasks still open; no direct deposit yet |
| | `bank_change_recent` | Changed bank account in the last week |
| **Leave and expenses** | `pto_over_carryover` | December, with more PTO than can carry over |
| | `expense_oldest_pending_days` | Age of the oldest unsubmitted expense |
| **Behavior this week** | `visits_<domain>` (8) | Page and article views in each domain |
| | `abandoned_<domain>` (8) | Workflows started and left unfinished in each domain |
| | `searches`, `chats`, `tickets_opened` | How many of each |
| **Ticket history** | `site_ticket_trend_<domain>` (8) | Tickets per 100 employees at the same client and site in that domain over the previous 8 weeks |
| **Text (added in notebook 02)** | `search_text_<intent>` (24) | Text classifier probabilities from this week's searches, summed |
| | `ask_text_<intent>` (24) | The same, from chats and tickets |

`chats`, `tickets_opened` and the `ask_text_` variables come only once someone is already asking, so the anticipation model **never uses them**. They are used in the in-the-moment test in notebook 03.

**Never used as variables:** health, religion, ethnicity, age, gender or other protected traits (guardrail G2). Marital status isn't stored; only the event of a recent marriage is, because it opens a benefits window.

## How the label was decided

Each week, a person's situation (from the records) sets how likely each need is. For example, a pay statement missing 24 hours of night differential makes "shift pay missing" very likely. One need, or none, is drawn from those odds. Behavior then follows the need, with noise:

- About 30% of needs stay quiet: the person does nothing visible that week.
- People wander into neighboring topics, and some searches match a related intent rather than the real one.
- Everyone browses seasonally, such as benefits pages in November and tax pages in January, need or not.
- A hidden "engagement" factor, which no model sees, changes how active each person is.

This keeps the problem realistic: the model can't read the answer off a single variable.

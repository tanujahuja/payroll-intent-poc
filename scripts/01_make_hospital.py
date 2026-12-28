"""Step 2: create Halden Health, a fictional 500-person hospital chain, with two years of records,
plus three fictional peer hospital clients of the same size in the same states.

Why the peers: one 500-person client produces too few examples of rarer needs (a few bank
changes or marriages a year) to train a model. A real platform trains across many clients,
while each client's knowledge base and rules stay its own. Halden is the demo client; the
peers only add training data.

Outputs (in ../data):
  employees.csv            one row per person: role, location, shift, pay rate, benefits
  timesheets.csv           one row per person per week: hours, overtime, night hours, missed punches
  pay_statements.csv       one row per person per biweekly payday, line by line
  life_events.csv          marriages, births or adoptions, moves, and when dependents were updated
  bank_changes.csv         changes to direct deposit accounts
  enrollments.csv          open enrollment progress for each plan year
  onboarding_tasks.csv     new hire tasks and when each was finished
  expenses.csv             expenses incurred and when they were submitted
  kb_articles.json         the client's knowledge base (one article per intent)
  hr_rules.json            Halden's HR and business rules (sample rules, plus two federal ones)

Everything is invented. Tax and premium figures are simplified approximations for a demo,
not tax guidance.
"""
import json
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from intents import INTENTS

OUT = Path(__file__).resolve().parent.parent / "data"
OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(2026)

START = date(2024, 12, 30)                       # Monday of the first week
WEEKS = [START + timedelta(weeks=i) for i in range(104)]
PAYDAYS = [date(2025, 1, 3) + timedelta(weeks=2 * i) for i in range(52)]
SIM_END = WEEKS[-1] + timedelta(days=6)

CLIENTS = {  # client_id: (name, prefix, [(city, state, employees)])
    "C01": ("Halden Health", "E", [("Columbus", "OH", 130), ("Cleveland", "OH", 110), ("Pittsburgh", "PA", 100),
                                   ("Philadelphia", "PA", 90), ("Newark", "NJ", 70)]),
    "C02": ("Peer hospital A", "A", [("Akron", "OH", 200), ("Toledo", "OH", 170), ("Erie", "PA", 130)]),
    "C03": ("Peer hospital B", "B", [("Harrisburg", "PA", 220), ("Allentown", "PA", 180), ("Philadelphia", "PA", 100)]),
    "C04": ("Peer hospital C", "C", [("Trenton", "NJ", 200), ("Camden", "NJ", 180), ("Philadelphia", "PA", 120)]),
}
ROLES = {  # family: (share, titles, hourly range, shift mix day/evening/night)
    "Nursing": (0.55, ["Registered nurse", "Licensed practical nurse", "Patient care tech", "Charge nurse"],
                (24, 58), (0.50, 0.15, 0.35)),
    "Technician": (0.20, ["Radiology technician", "Lab technician", "Respiratory therapist", "Pharmacy technician"],
                   (25, 42), (0.70, 0.15, 0.15)),
    "Clerical": (0.15, ["Unit clerk", "Patient registrar", "Medical records specialist", "Scheduler"],
                 (17, 26), (0.90, 0.10, 0.0)),
    "Contractor": (0.10, ["Contract IT analyst", "Travel nurse", "Contract coder"],
                   (38, 78), (0.70, 0.0, 0.30)),
}
STATE_TAX = {"OH": 0.0275, "PA": 0.0307, "NJ": 0.030}   # simplified flat rates
PHILLY_WAGE_TAX = 0.0344                                 # approximate nonresident rate, simplified
NIGHT_DIFF, EVENING_DIFF = 4.00, 2.00                    # sample $/hour
PREMIUM = {"PPO": 128.0, "HDHP": 62.0, "Waived": 0.0}     # per paycheck, employee only; 2025
DEPENDENT_PREMIUM = 88.0                                 # per dependent per paycheck, capped at 3

# Four demo personas, placed at fixed ids so the app and the data agree.
PERSONAS = {
    "E0007": dict(first_name="Dana", last_initial="R", city="Cleveland", state="OH", home_state="OH",
                  family="Nursing", title="Registered nurse", shift="Night", part_time=0,
                  hire=date(2020, 3, 9), rate=47.50, worker="Employee"),
    "E0112": dict(first_name="Marcus", last_initial="T", city="Pittsburgh", state="PA", home_state="PA",
                  family="Technician", title="Radiology technician", shift="Day", part_time=0,
                  hire=date(2023, 6, 12), rate=34.20, worker="Employee"),
    "E0233": dict(first_name="Alex", last_initial="K", city="Columbus", state="OH", home_state="OH",
                  family="Clerical", title="Unit clerk", shift="Day", part_time=0,
                  hire=date(2026, 12, 10), rate=19.75, worker="Employee"),
    "E0361": dict(first_name="Jordan", last_initial="M", city="Philadelphia", state="PA", home_state="NJ",
                  family="Contractor", title="Contract IT analyst", shift="Day", part_time=0,
                  hire=date(2025, 6, 2), rate=64.00, worker="Contractor"),
}


def rand_date(a, b):
    return a + timedelta(days=int(rng.integers(0, (b - a).days + 1)))


# ---------------- employees ----------------
rows = []
for cid, (cname, prefix, sites) in CLIENTS.items():
    n_total = sum(n for _, _, n in sites)
    ids = [f"{prefix}{i:04d}" for i in range(1, n_total + 1)]
    cities = [(c, st) for c, st, n in sites for _ in range(n)]
    order = rng.permutation(n_total)
    fams = list(ROLES)
    fam_draw = rng.choice(fams, n_total, p=[ROLES[f][0] for f in fams])
    for i, eid in enumerate(ids):
        if eid in PERSONAS:
            p = PERSONAS[eid]
            rows.append(dict(client_id=cid, client_name=cname, employee_id=eid, first_name=p["first_name"],
                             last_initial=p["last_initial"], city=p["city"], work_state=p["state"],
                             home_state=p["home_state"], role_family=p["family"], job_title=p["title"],
                             worker_type=p["worker"], part_time=p["part_time"], shift=p["shift"],
                             hire_date=p["hire"], hourly_rate=p["rate"]))
            continue
        fam = fam_draw[i]
        _, titles, (lo, hi), mix = ROLES[fam]
        city, state = cities[order[i]]
        home = state
        if city == "Philadelphia" and rng.random() < 0.35:
            home = "NJ"
        elif state == "NJ" and rng.random() < 0.12:
            home = "PA"
        # Hospitals turn over staff quickly: about 1 in 3 people were hired during the two years
        hire = rand_date(date(2010, 1, 1), date(2024, 12, 1)) if rng.random() < 0.67 else rand_date(date(2025, 1, 6), date(2026, 11, 30))
        rows.append(dict(client_id=cid, client_name=cname, employee_id=eid, first_name="", last_initial="",
                         city=city, work_state=state, home_state=home, role_family=fam,
                         job_title=rng.choice(titles), worker_type="Contractor" if fam == "Contractor" else "Employee",
                         part_time=int(fam in ("Nursing", "Clerical") and rng.random() < 0.15),
                         shift=rng.choice(["Day", "Evening", "Night"], p=mix), hire_date=hire,
                         hourly_rate=round(float(rng.uniform(lo, hi)), 2)))
emp = pd.DataFrame(rows)
N = len(emp)
is_emp = emp.worker_type == "Employee"
emp["enrolled_401k"] = np.where(is_emp, rng.random(N) < 0.70, False).astype(int)
emp["contribution_type"] = np.where(emp.enrolled_401k == 1, np.where(rng.random(N) < 0.25, "Roth", "Traditional"), "None")
emp["contribution_pct"] = np.where(emp.enrolled_401k == 1, rng.integers(3, 11, N), 0)
emp["medical_plan"] = np.where(is_emp, rng.choice(["PPO", "HDHP", "Waived"], N, p=[0.45, 0.35, 0.20]), "Not eligible")
emp["dependents_at_start"] = np.where(emp.medical_plan.isin(["PPO", "HDHP"]), rng.choice([0, 1, 2, 3], N, p=[0.45, 0.25, 0.2, 0.1]), 0)
emp["pto_balance_start_hours"] = np.where(is_emp, rng.integers(8, 160, N), 0)
emp["floats_between_sites"] = ((emp.role_family.isin(["Nursing", "Technician"]) & (rng.random(N) < 0.10)) | (emp.role_family == "Contractor")).astype(int)
# Persona tweaks so their stories are visible in the records
emp.loc[emp.employee_id == "E0007", ["enrolled_401k", "contribution_type", "contribution_pct", "medical_plan", "dependents_at_start", "pto_balance_start_hours"]] = [1, "Traditional", 6, "PPO", 1, 96]
emp.loc[emp.employee_id == "E0112", ["enrolled_401k", "contribution_type", "contribution_pct", "medical_plan", "dependents_at_start", "pto_balance_start_hours"]] = [0, "None", 0, "PPO", 0, 64]
emp.loc[emp.employee_id == "E0233", ["enrolled_401k", "contribution_type", "contribution_pct", "medical_plan", "dependents_at_start", "pto_balance_start_hours"]] = [0, "None", 0, "Waived", 0, 0]
emp.to_csv(OUT / "employees.csv", index=False)

# ---------------- events in each person's life ----------------
life, banks, onboard, enroll, expenses = [], [], [], [], []
rng2 = np.random.default_rng(77)
for _, e in emp.iterrows():
    eid, hire = e.employee_id, e.hire_date
    # Life events: per year, marriage 3%, birth or adoption 4%, move 4%
    for yr in (2025, 2026):
        for kind, p in (("Marriage", 0.03), ("Birth or adoption", 0.04), ("Move", 0.04)):
            if e.worker_type == "Contractor" and kind != "Move":
                continue
            if rng.random() < p and hire < date(yr, 12, 1):
                d = rand_date(max(date(yr, 1, 1), hire), date(yr, 12, 15))
                to_state = e.home_state
                if kind == "Move" and rng.random() < 0.35:
                    to_state = rng.choice([s for s in ("OH", "PA", "NJ") if s != e.home_state])
                    if rng2.random() < 0.25:
                        to_state = rng2.choice(["NY", "DE"])
                r = rng.random()
                upd = d + timedelta(days=int(rng.integers(2, 30))) if r < 0.55 else (d + timedelta(days=int(rng.integers(31, 90))) if r < 0.75 else None)
                life.append(dict(employee_id=eid, event_type=kind, event_date=d, new_state=to_state if kind == "Move" else "",
                                 records_updated_date=upd))
    # Dependent leaving coverage (divorce, a child ageing out): about 2% a year. Separate random stream,
    # so the rest of the hospital stays exactly as before.
    for yr in (2025, 2026):
        if e.worker_type == "Employee" and rng2.random() < 0.02 and hire < date(yr, 12, 1):
            d = rand_date(max(date(yr, 1, 1), hire), date(yr, 12, 15))
            upd = d + timedelta(days=int(rng2.integers(2, 40))) if rng2.random() < 0.6 else None
            life.append(dict(employee_id=eid, event_type="Dependent removed", event_date=d, new_state="", records_updated_date=upd))
    # Bank changes: about 4% a year
    for yr in (2025, 2026):
        if rng.random() < 0.04 and hire < date(yr, 12, 1):
            banks.append(dict(employee_id=eid, change_date=rand_date(max(date(yr, 1, 1), hire), date(yr, 12, 15))))
    # New hires in the simulation window get onboarding tasks
    if hire >= date(2025, 1, 1):
        tasks = ["Form I-9", "Form W-4", "Direct deposit", "Policy acknowledgments"] + (["Benefits enrollment"] if e.worker_type == "Employee" else [])
        for t in tasks:
            lag = int(rng.choice([0, 1, 2, 4, 7, 12, 20], p=[0.25, 0.2, 0.15, 0.15, 0.1, 0.1, 0.05]))
            onboard.append(dict(employee_id=eid, task=t, due_date=hire + timedelta(days=3 if t == "Form I-9" else 14),
                                completed_date=hire + timedelta(days=lag)))
    # Open enrollment for plan years 2026 and 2027 (November 2025 and November 2026)
    if e.worker_type == "Employee":
        for yr in (2025, 2026):
            if hire > date(yr, 11, 1):
                continue
            start = rand_date(date(yr, 11, 1), date(yr, 11, 26)) if rng.random() < 0.9 else None
            stalled = start is not None and rng.random() < 0.18
            done = None
            if start:
                done = start + timedelta(days=int(rng.integers(0, 3) if not stalled else rng.integers(4, 25)))
                if done > date(yr, 11, 30):
                    done = None if rng.random() < 0.5 else date(yr, 11, 30)
            enroll.append(dict(employee_id=eid, plan_year=yr + 1, started_date=start, completed_date=done,
                               stalled_at_step="Retirement contribution type" if stalled else ""))
    # Expenses: people who float between sites, and contractors
    if e.floats_between_sites:
        for m in range(24):
            if rng.random() < 0.5:
                inc = rand_date(date(2025 + m // 12, m % 12 + 1, 1), date(2025 + m // 12, m % 12 + 1, 28))
                lag = int(rng.choice([3, 10, 25, 45, 70], p=[0.3, 0.3, 0.2, 0.12, 0.08]))
                expenses.append(dict(employee_id=eid, expense_type="Mileage between sites", incurred_date=inc,
                                     amount=round(float(rng.uniform(18, 140)), 2), submitted_date=inc + timedelta(days=lag)))

# Persona stories
life.append(dict(employee_id="E0112", event_type="Marriage", event_date=date(2026, 11, 25), new_state="", records_updated_date=None))
expenses += [dict(employee_id="E0361", expense_type="Mileage between sites", incurred_date=date(2026, 10, 14), amount=86.40, submitted_date=None),
             dict(employee_id="E0361", expense_type="Training course", incurred_date=date(2026, 11, 3), amount=249.00, submitted_date=None)]
for t in ["Form I-9", "Form W-4", "Direct deposit", "Policy acknowledgments", "Benefits enrollment"]:
    onboard.append(dict(employee_id="E0233", task=t, due_date=date(2026, 12, 13) if t == "Form I-9" else date(2026, 12, 24),
                        completed_date=date(2026, 12, 10) if t in ("Form I-9", "Policy acknowledgments") else None))
enroll = [r for r in enroll if not (r["employee_id"] == "E0112" and r["plan_year"] == 2027)]
enroll.append(dict(employee_id="E0112", plan_year=2027, started_date=date(2026, 11, 28), completed_date=None,
                   stalled_at_step="Retirement contribution type"))

pd.DataFrame(life).to_csv(OUT / "life_events.csv", index=False)
pd.DataFrame(banks).to_csv(OUT / "bank_changes.csv", index=False)
pd.DataFrame(onboard).to_csv(OUT / "onboarding_tasks.csv", index=False)
pd.DataFrame(enroll).to_csv(OUT / "enrollments.csv", index=False)
pd.DataFrame(expenses).to_csv(OUT / "expenses.csv", index=False)

# ---------------- weekly timesheets ----------------
ts = []
for _, e in emp.iterrows():
    for wk in WEEKS:
        if wk + timedelta(days=6) < e.hire_date:
            continue
        if e.role_family == "Nursing":
            sched = 36.0
        else:
            sched = 40.0
        if e.part_time:
            sched /= 2
        ot = float(rng.poisson(2.0)) * (4 if e.role_family == "Nursing" else 2) if rng.random() < 0.25 else 0.0
        hours = sched + ot
        miss = int(rng.poisson(0.15 if e["shift"] == "Night" else 0.06))
        ts.append(dict(employee_id=e.employee_id, week_start=wk, scheduled_hours=sched, overtime_hours=ot,
                       night_hours=hours if e["shift"] == "Night" else 0.0, evening_hours=hours if e["shift"] == "Evening" else 0.0,
                       missed_punches=miss, missed_punches_fixed_same_week=int(miss > 0 and rng.random() < 0.45)))
# Dana's story: overtime and a missed clock-out in the week of Dec 7, 2026
tsdf = pd.DataFrame(ts)
m = (tsdf.employee_id == "E0007") & (tsdf.week_start == date(2026, 12, 7))
tsdf.loc[m, ["overtime_hours", "night_hours", "missed_punches", "missed_punches_fixed_same_week"]] = [12.0, 48.0, 1, 0]
tsdf.to_csv(OUT / "timesheets.csv", index=False)

# ---------------- biweekly pay statements ----------------
dep_changes = {}
for r in life:
    if r["event_type"] in ("Marriage", "Birth or adoption") and r["records_updated_date"]:
        dep_changes.setdefault(r["employee_id"], []).append(r["records_updated_date"])
tsdf["week_start"] = pd.to_datetime(tsdf.week_start)
pay = []
emp_i = emp.set_index("employee_id")
for eid, g in tsdf.groupby("employee_id"):
    e = emp_i.loc[eid]
    g = g.set_index("week_start")
    for pd_ in PAYDAYS:
        w2, w1 = pd.Timestamp(pd_ - timedelta(days=18)), pd.Timestamp(pd_ - timedelta(days=11))
        weeks = g.loc[(g.index >= w2) & (g.index <= w1)]
        if weeks.empty:
            continue
        reg = float(weeks.scheduled_hours.sum()); ot = float(weeks.overtime_hours.sum())
        night = float(weeks.night_hours.sum()); eve = float(weeks.evening_hours.sum())
        # Pay errors: some night or evening hours occasionally miss their differential
        unpaid_diff = 0.0
        if (night > 0 or eve > 0) and rng.random() < 0.035:
            unpaid_diff = float(rng.choice([8, 12, 24]))
        if eid == "E0007" and pd_ == date(2026, 12, 18):
            unpaid_diff = 24.0
        diff_rate = NIGHT_DIFF if night > 0 else EVENING_DIFF
        diff_hours = max(0.0, (night or eve) - unpaid_diff)
        gross = e.hourly_rate * reg + 1.5 * e.hourly_rate * ot + diff_rate * diff_hours
        yr_factor = 1.06 if pd_.year == 2026 else 1.0
        deps = int(e.dependents_at_start) + sum(1 for d in dep_changes.get(eid, []) if d <= pd_)
        premium = PREMIUM.get(e.medical_plan, 0.0) * yr_factor + DEPENDENT_PREMIUM * min(deps, 3) * yr_factor * (e.medical_plan in ("PPO", "HDHP"))
        k_pre = gross * e.contribution_pct / 100 if e.contribution_type == "Traditional" else 0.0
        k_roth = gross * e.contribution_pct / 100 if e.contribution_type == "Roth" else 0.0
        taxable = gross - premium - k_pre
        fed = 0.10 * taxable + 0.0765 * (gross - premium)
        state_tax = STATE_TAX[e.work_state] * taxable
        local = PHILLY_WAGE_TAX * gross if e.city == "Philadelphia" else 0.0
        net = gross - premium - k_pre - k_roth - fed - state_tax - local
        pay.append(dict(employee_id=eid, pay_date=pd_, regular_hours=reg, overtime_hours=ot,
                        differential_hours_paid=diff_hours, differential_hours_unpaid=unpaid_diff,
                        gross_pay=round(gross, 2), medical_premium=round(premium, 2), k401_pretax=round(k_pre, 2),
                        k401_roth=round(k_roth, 2), federal_tax_and_fica=round(fed, 2), state_tax=round(state_tax, 2),
                        local_tax=round(local, 2), net_pay=round(net, 2)))
pay = pd.DataFrame(pay)
pay.to_csv(OUT / "pay_statements.csv", index=False)

# ---------------- knowledge base and rules ----------------
KB_NOTES = {
    "pay_change_explain": "Halden's medical premiums rise on the first paycheck of each January. Most January drops come from new benefit choices or premiums, not errors.",
    "pay_shift_missing": "Night differential is $4.00 an hour and evening differential $2.00 (sample rates). Payroll fixes missing differential on an off-cycle check within 5 business days.",
    "comp_breakdown": "The total compensation statement includes the hospital's share of medical premiums and the 401(k) match.",
    "w4_update": "W-4 changes take effect on the next payroll. Use the estimator before changing your filing status.",
    "tax_forms": "W-2s are available in the tax forms center by January 31. Corrected W-2s are posted within 10 business days of a request.",
    "multistate_tax": "Staff who live in New Jersey and work in Philadelphia pay Philadelphia wage tax. Update your home address so the right state forms are on file.",
    "enrollment_choice": "Open enrollment runs November 1 to 30. If you do nothing, your current medical plan rolls over, but an FSA does not.",
    "benefits_eligibility": "Full-time staff are eligible on the first of the month after hire. Part-time staff working 24 or more hours a week get medical and dental. Contractors get benefits through their agency.",
    "dependent_change": "Marriage, birth and adoption allow plan changes within 30 days of the event. Upload a marriage or birth certificate in the add-a-dependent flow.",
    "k401_roth_vs_trad": "Halden matches 50% of the first 6% you contribute, for either Roth or traditional. The calculator shows the effect on each paycheck; it does not recommend an option.",
    "k401_change": "Contribution changes take effect on the next pay period. The 2027 limit is shown in the calculator.",
    "k401_match_vesting": "The employer match vests 20% a year and is fully vested after 5 years of service.",
    "missed_punch": "Timesheet corrections are due 2 days before payday. Your manager approves corrections in the same flow.",
    "overtime_rules": "Halden uses the 8-and-80 overtime rule for nursing staff (sample): overtime after 8 hours a day or 80 hours in two weeks.",
    "expense_claim": "Submit expenses within 60 days. Mileage between Halden sites is reimbursed at the published rate (sample).",
    "pto_carryover": "Up to 40 hours of PTO carry over past December 31. Hours above 40 are not paid out (sample policy).",
    "unpaid_leave": "Unpaid leave of up to 2 weeks needs manager approval. Medical and dental premiums continue during unpaid leave.",
    "shift_swap": "Shift swaps between staff with the same certification are approved by the charge nurse in the scheduling tool.",
    "life_marriage": "After a marriage, review your W-4, add your spouse within 30 days if you want them covered, and update your name if it changed.",
    "life_child": "Add a new child within 30 days of birth or adoption. Coverage starts on the date of birth or placement.",
    "life_move": "Update your home address first. If you moved to another state, payroll updates your state tax setup from your new address.",
    "onboarding_tasks": "Form I-9 Section 1 is due on your first day. Other tasks are due within 14 days of your start date.",
    "direct_deposit_setup": "Without direct deposit, your first pay arrives as a paper check at your site's HR office. Set it up before the payroll cutoff to be paid on payday.",
    "bank_change": "Bank changes made after the payroll cutoff apply from the following paycheck. This paycheck goes to your previous account.",
}
kb = [dict(article_id=f"KB-{i + 101}", intent=k, domain=v["domain"], title=v["label"], tool=v["tool"],
           client_note=KB_NOTES[k], source="Halden Health employee handbook (fictional)")
      for i, (k, v) in enumerate(INTENTS.items())]
json.dump(kb, open(OUT / "kb_articles.json", "w"), indent=1)

rules = [
    dict(rule_id="R1", name="Open enrollment", window="Nov 1-30", applies_to="Employees", action="Remind people who haven't finished; more firmly in the last 5 days", intents=["enrollment_choice", "k401_roth_vs_trad"]),
    dict(rule_id="R2", name="Life event window", window="30 days after a marriage, birth or adoption", applies_to="Employees", action="Count down days left; link the right checklist", intents=["dependent_change", "life_marriage", "life_child"]),
    dict(rule_id="R3", name="Timesheet cutoff", window="2 days before payday", applies_to="Everyone", action="Flag missed punches before the cutoff", intents=["missed_punch"]),
    dict(rule_id="R4", name="Bank change timing", window="After the payroll cutoff", applies_to="Everyone", action="Explain where this paycheck goes", intents=["bank_change"]),
    dict(rule_id="R5", name="W-4 effective date", window="Next payroll", applies_to="Everyone", action="Show when a change will appear on pay", intents=["w4_update"]),
    dict(rule_id="R6", name="401(k) effective date", window="Next pay period", applies_to="Employees", action="Show when a change takes effect", intents=["k401_change", "k401_roth_vs_trad"]),
    dict(rule_id="R7", name="PTO carryover", window="Dec 1-31", applies_to="Employees", action="Remind people with more than 40 hours", intents=["pto_carryover"]),
    dict(rule_id="R8", name="New hire paperwork", window="I-9 Section 1 by the first day (federal); other tasks within 14 days", applies_to="New hires", action="Remind of open tasks with due dates", intents=["onboarding_tasks", "direct_deposit_setup"]),
    dict(rule_id="R9", name="W-2 availability", window="By Jan 31 (federal)", applies_to="Everyone", action="Point January questions to the tax forms center", intents=["tax_forms"]),
    dict(rule_id="R10", name="Expense claims", window="Within 60 days", applies_to="Everyone", action="Remind people with expenses nearing the limit", intents=["expense_claim"]),
    dict(rule_id="R11", name="Contractor eligibility", window="Always", applies_to="Contractors", action="Show contractors only the benefits they can get", intents=["benefits_eligibility"]),
    dict(rule_id="G1", name="No financial advice", window="Always", applies_to="Everyone", action="Explain options and show the person's numbers; never recommend one", intents=["k401_roth_vs_trad", "k401_change"]),
    dict(rule_id="G2", name="No protected traits", window="Always", applies_to="Everyone", action="Health, religion, ethnicity and similar fields are never used as signals", intents=[]),
    dict(rule_id="G3", name="Contact limit", window="Per week", applies_to="Everyone", action="At most one proactive email or notification a week; the in-app panel can show more", intents=[]),
    dict(rule_id="G4", name="Employee completes changes", window="Always", applies_to="Everyone", action="Nothing changes pay, bank or tax details unless the employee completes the step or payroll approves it", intents=[]),
]
json.dump(rules, open(OUT / "hr_rules.json", "w"), indent=1)

print("employees", len(emp), "| timesheet rows", len(tsdf), "| pay statements", len(pay),
      "| life events", len(life), "| bank changes", len(banks), "| onboarding tasks", len(onboard),
      "| enrollments", len(enroll), "| expenses", len(expenses))
print(emp.groupby(["client_name", "role_family"]).size().unstack(fill_value=0))

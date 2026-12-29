"""Step 3: simulate two years of employee behavior at Halden Health and build the training data.

For every employee and every week, we work out their situation from the records (step 2),
decide whether they had a need that week (the label), and simulate what they did in the
portal: page visits, searches, help articles, workflows started or abandoned, chats and
tickets.

Outputs (in ../data):
  app_events.csv        every simulated event in the portal, with timestamps and any typed text
  ticket_history.csv    tickets employees opened, with how they were resolved
  query_phrasings.csv   the phrasings behind search and chat text, split into train and test
  features.csv          one row per employee-week: every model variable, plus the label
                        (the need that week, or "none")

Text-derived variables (what the text classifier reads in searches, chats and tickets) are
added in Phase 3, after the classifier is trained.
"""
from datetime import date, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from intents import INTENTS, DOMAINS

D = Path(__file__).resolve().parent.parent / "data"
rng = np.random.default_rng(7)

emp = pd.read_csv(D / "employees.csv", parse_dates=["hire_date"])
ts = pd.read_csv(D / "timesheets.csv", parse_dates=["week_start"])
pay = pd.read_csv(D / "pay_statements.csv", parse_dates=["pay_date"])
life = pd.read_csv(D / "life_events.csv", parse_dates=["event_date", "records_updated_date"])
banks = pd.read_csv(D / "bank_changes.csv", parse_dates=["change_date"])
onb = pd.read_csv(D / "onboarding_tasks.csv", parse_dates=["due_date", "completed_date"])
enr = pd.read_csv(D / "enrollments.csv", parse_dates=["started_date", "completed_date"])
exp = pd.read_csv(D / "expenses.csv", parse_dates=["incurred_date", "submitted_date"])

START = pd.Timestamp("2024-12-30")
WEEKS = [date(2024, 12, 30) + timedelta(weeks=i) for i in range(104)]
TEST_START = date(2026, 6, 29)   # first week of the test period (weeks of July 2026 onward)
PAYDAYS = pd.to_datetime(sorted(pay.pay_date.unique()))

# ---------------- phrasings: split by wording, so the test uses unseen phrasings ----------------
phr = []
for k, v in INTENTS.items():
    p = list(v["phrasings"])
    order = rng.permutation(len(p))
    n_test = max(2, round(len(p) * 0.25))
    for j, idx in enumerate(order):
        phr.append(dict(phrasing_id=f"{k}-{idx:02d}", intent=k, domain=v["domain"], text=p[idx],
                        split="test" if j < n_test else "train"))
phr = pd.DataFrame(phr)
phr.to_csv(D / "query_phrasings.csv", index=False)
# Text in the portal follows the split by time: weeks before July 2026 use training phrasings only,
# later weeks use held-out phrasings only. The classifier is therefore tested on wording it never saw.
by_intent = {sp: {k: g.text.tolist() for k, g in phr[phr.split == sp].groupby("intent")} for sp in ("train", "test")}
SIBLINGS = {k: [j for j in INTENTS if INTENTS[j]["domain"] == v["domain"] and j != k] for k, v in INTENTS.items()}
TICKET_WRAPS = ["{p}.", "Hi, {p}?", "Need help: {p}.", "{p}. I tried the help pages but couldn't figure it out.",
                "Question: {p}. Thanks.", "Hello, {p}. Please call me back.", "{p}? This is urgent, payday is coming."]
INTENT_IDS = list(INTENTS)


def noisy(text):
    """Make typed text look typed: drop a word, a typo, or a filler."""
    w = text.split()
    r = rng.random()
    if r < 0.15 and len(w) > 3:
        w.pop(rng.integers(len(w)))
    elif r < 0.25:
        i = rng.integers(len(w)); t = w[i]
        if len(t) > 4:
            j = rng.integers(1, len(t) - 1); w[i] = t[:j] + t[j + 1:]
    elif r < 0.32:
        w = ["help"] + w
    return " ".join(w)


# ---------------- per-person lookups (plain Python structures, for speed) ----------------
def d_(x):
    return None if pd.isna(x) else x.date()


pay_by, ts_by, life_by, bank_by, onb_by, enr_by, exp_by = {}, {}, {}, {}, {}, {}, {}
for r in pay.sort_values("pay_date").itertuples():
    pay_by.setdefault(r.employee_id, []).append((r.pay_date.date(), r.net_pay, r.differential_hours_unpaid))
for r in ts.itertuples():
    ts_by.setdefault(r.employee_id, {})[r.week_start.date()] = (r.overtime_hours, r.missed_punches, r.missed_punches_fixed_same_week)
for r in life.itertuples():
    life_by.setdefault(r.employee_id, []).append((r.event_type, r.event_date.date(), d_(r.records_updated_date), r.new_state))
for r in banks.itertuples():
    bank_by.setdefault(r.employee_id, []).append(r.change_date.date())
for r in onb.itertuples():
    onb_by.setdefault(r.employee_id, []).append((r.task, d_(r.completed_date)))
for r in enr.itertuples():
    enr_by.setdefault(r.employee_id, {})[r.plan_year] = (d_(r.started_date), d_(r.completed_date), isinstance(r.stalled_at_step, str) and len(r.stalled_at_step) > 0)
for r in exp.itertuples():
    exp_by.setdefault(r.employee_id, []).append((r.incurred_date.date(), d_(r.submitted_date)))
pto_over = {(e, y): rng.random() < 0.35 for e in emp.employee_id for y in (2024, 2025, 2026)}
PAYDAY_LIST = [p.date() for p in PAYDAYS]

ASK_TICKET = {"often": 0.20, "sometimes": 0.10, "rarely": 0.03}
ASK_CHAT = {"often": 0.25, "sometimes": 0.18, "rarely": 0.08}
COMPLEX = {"enrollment_choice", "k401_roth_vs_trad", "dependent_change", "w4_update",
           "direct_deposit_setup", "expense_claim", "bank_change", "multistate_tax"}
STEP = {"enrollment_choice": "Choose medical plan", "k401_roth_vs_trad": "Retirement contribution type",
        "dependent_change": "Upload certificate", "w4_update": "Filing status",
        "direct_deposit_setup": "Enter bank details", "expense_claim": "Attach receipt",
        "bank_change": "Confirm new account", "multistate_tax": "Work location"}


def situation(e, wk):
    """Everything the records say about this person in the week starting wk (a date)."""
    eid = e.employee_id
    end = wk + timedelta(days=6)
    hire = e.hire_date.date()
    s = {}
    s["tenure_weeks"] = (wk - hire).days // 7
    s["new_hire"] = int(0 <= (wk - hire).days < 30)
    s["contractor"] = int(e.worker_type == "Contractor")
    s["part_time"] = int(e.part_time)
    s["shift_night"] = int(e["shift"] == "Night")
    s["shift_evening"] = int(e["shift"] == "Evening")
    s["lives_other_state"] = int(e.home_state != e.work_state)
    s["works_philadelphia"] = int(e.city == "Philadelphia")
    for f in ("Nursing", "Technician", "Clerical", "Contractor"):
        s[f"role_{f.lower()}"] = int(e.role_family == f)
    s["floats_between_sites"] = int(e.floats_between_sites)
    s["enrolled_401k"] = int(e.enrolled_401k)
    # Calendar
    s["month"] = wk.month if wk.day <= 25 else end.month
    nxt = next((p for p in PAYDAY_LIST if p >= wk), None)
    s["days_to_payday"] = (nxt - wk).days if nxt else 14
    s["payday_this_week"] = int(s["days_to_payday"] <= 6)
    in_oe = wk.month == 11 or (wk.month == 10 and end.month == 11)
    s["open_enrollment_days_left"] = max(0, (date(wk.year, 11, 30) - wk).days + 1) if in_oe else 0
    s["w2_season"] = int(wk.month == 1 or (wk.month == 2 and wk.day <= 15))
    s["december"] = int(wk.month == 12)
    # Pay statements
    s["net_pay_change_pct"], s["differential_hours_unpaid"], s["new_statement_this_week"] = 0.0, 0.0, 0
    recent = [p for p in pay_by.get(eid, []) if p[0] <= end]
    if recent:
        last = recent[-1]
        s["new_statement_this_week"] = int(last[0] >= wk)
        if (end - last[0]).days <= 10:
            s["differential_hours_unpaid"] = float(last[2])
            if len(recent) > 1 and recent[-2][1] > 0:
                s["net_pay_change_pct"] = round(100 * (last[1] - recent[-2][1]) / recent[-2][1], 1)
    # Time
    row = ts_by.get(eid, {}).get(wk)
    s["overtime_hours"] = float(row[0]) if row else 0.0
    s["missed_punches_open"] = int(row[1] - (row[1] if row[2] else 0)) if row else 0
    # Benefits enrollment
    s["enrollment_incomplete"], s["enrollment_stalled_retirement"] = 0, 0
    if s["open_enrollment_days_left"] > 0 and e.worker_type == "Employee":
        r = enr_by.get(eid, {}).get(wk.year + 1)
        if r:
            started, done_d, stalled = r
            done = done_d is not None and done_d <= wk
            s["enrollment_incomplete"] = int(not done)
            s["enrollment_stalled_retirement"] = int(stalled and started is not None and started <= end and not done)
        elif hire <= date(wk.year, 11, 1):
            s["enrollment_incomplete"] = 1
    # Life events
    for k in ("life_event_days_ago", "dependent_update_pending", "moved_recently", "moved_to_other_state", "life_event_marriage", "life_event_child",
              "life_event_removed", "tax_setup_pending"):
        s[k] = 0
    for kind, ev_d, upd, new_state in life_by.get(eid, []):
        ago = (end - ev_d).days
        if 0 <= ago <= 45 and kind != "Move":
            s["life_event_days_ago"] = ago
            s["life_event_marriage"] = int(kind == "Marriage")
            s["life_event_child"] = int(kind == "Birth or adoption")
            s["life_event_removed"] = int(kind == "Dependent removed")
            s["dependent_update_pending"] = int(ago <= 30 and (upd is None or upd > end))
        other = isinstance(new_state, str) and new_state != e.home_state
        if kind == "Move" and 0 <= ago <= 21:
            s["moved_recently"] = 1
            s["moved_to_other_state"] = int(other)
        if kind == "Move" and other and 0 <= ago:
            # living somewhere new changes which state taxes apply, until payroll's tax setup is updated
            s["lives_other_state"] = int(new_state != e.work_state)
            s["tax_setup_pending"] = int(ago <= 120 and (upd is None or upd > end))
    # Onboarding and banking
    s["onboarding_tasks_open"], s["direct_deposit_missing"] = 0, 0
    if 0 <= (wk - hire).days < 45:
        open_ = [t for t, c in onb_by.get(eid, []) if c is None or c > end]
        s["onboarding_tasks_open"] = len(open_)
        s["direct_deposit_missing"] = int("Direct deposit" in open_)
    s["bank_change_recent"] = int(any(0 <= (end - d).days <= 7 for d in bank_by.get(eid, [])))
    s["pto_over_carryover"] = int(s["december"] and pto_over[(eid, wk.year)] and e.worker_type == "Employee" and s["tenure_weeks"] >= 26)
    # Expenses
    pend = [inc for inc, sub in exp_by.get(eid, []) if inc <= end and (sub is None or sub > end)]
    s["expense_oldest_pending_days"] = (end - min(pend)).days if pend else 0
    return s


ANYONE = ["pay_change_explain", "comp_breakdown", "tax_forms", "w4_update", "k401_roth_vs_trad", "k401_change", "k401_match_vesting",
          "overtime_rules", "pto_carryover", "benefits_eligibility", "enrollment_choice", "shift_swap", "unpaid_leave", "expense_claim"]

def need_weights(s):
    """How likely each need is this week, given the situation. (Hidden from the model.)"""
    big_change = abs(s["net_pay_change_pct"]) >= 8
    w = {
        "pay_change_explain": 0.003 + 0.12 * big_change * s["new_statement_this_week"] + 0.04 * s["w2_season"] * s["new_statement_this_week"],
        "pay_shift_missing": 0.002 + 0.55 * (s["differential_hours_unpaid"] > 0),
        "comp_breakdown": 0.002 + 0.01 * (s["tenure_weeks"] < 26),
        "w4_update": 0.002 + 0.12 * (s["life_event_days_ago"] > 0) * (1 - s["life_event_removed"]) + 0.03 * s["w2_season"] + 0.06 * s["new_hire"]
                     + 0.04 * s["tax_setup_pending"],
        "tax_forms": 0.002 + 0.10 * s["w2_season"] + 0.08 * s["new_hire"],
        "multistate_tax": 0.002 + 0.02 * s["lives_other_state"] + 0.05 * s["lives_other_state"] * s["w2_season"] + 0.35 * s["moved_to_other_state"]
                          + 0.12 * s["tax_setup_pending"],
        "enrollment_choice": 0.25 * s["enrollment_incomplete"] * (1 - s["enrollment_stalled_retirement"]),
        "benefits_eligibility": 0.002 + 0.14 * s["new_hire"] + 0.015 * s["part_time"] + 0.03 * s["contractor"],
        "dependent_change": 0.30 * s["dependent_update_pending"],
        "k401_roth_vs_trad": 0.002 + 0.45 * s["enrollment_stalled_retirement"] + 0.03 * s["new_hire"],
        "k401_change": 0.002 + 0.025 * s["december"] + 0.025 * s["w2_season"],
        "k401_match_vesting": 0.002 + 0.01 * (50 <= s["tenure_weeks"] <= 60) + 0.006 * s["enrolled_401k"],
        "missed_punch": 0.004 + 0.35 * (s["missed_punches_open"] > 0),
        "overtime_rules": 0.002 + 0.03 * (s["overtime_hours"] >= 8) + 0.05 * (s["overtime_hours"] >= 12),
        "expense_claim": 0.002 + 0.22 * (s["expense_oldest_pending_days"] > 40),
        "pto_carryover": 0.002 + 0.12 * s["pto_over_carryover"],
        "unpaid_leave": 0.002,
        "shift_swap": 0.005 + 0.01 * s["december"] + 0.003 * s["shift_night"],
        "life_marriage": 0.30 * s["life_event_marriage"] * (s["life_event_days_ago"] <= 14),
        "life_child": 0.30 * s["life_event_child"] * (s["life_event_days_ago"] <= 14),
        "life_move": 0.45 * s["moved_recently"],
        "onboarding_tasks": 0.35 * (s["onboarding_tasks_open"] > 0),
        "direct_deposit_setup": 0.65 * s["direct_deposit_missing"],
        "bank_change": 0.6 * s["bank_change_recent"],
    }
    if s["contractor"]:
        for k in ("enrollment_choice", "dependent_change", "k401_roth_vs_trad", "k401_change", "k401_match_vesting", "pto_carryover"):
            w[k] = 0.0
    return w


def ts_in(wk, night):
    day = int(rng.integers(0, 7))
    hour = int(rng.choice([0, 1, 2, 3, 4, 5, 6, 22, 23]) if night and rng.random() < 0.6 else rng.integers(7, 22))
    return datetime(wk.year, wk.month, wk.day) + timedelta(days=day, hours=hour, minutes=int(rng.integers(0, 60)))


events, tickets, feats = [], [], []
for _, e in emp.iterrows():
    night = e["shift"] == "Night"
    for wk in WEEKS:
        if wk + timedelta(days=6) < e.hire_date.date():
            continue
        s = situation(e, wk)
        w = need_weights(s)
        total = sum(w.values())
        need = "none"
        if rng.random() < min(0.95, total):
            need = rng.choice(INTENT_IDS, p=np.array([w[k] for k in INTENT_IDS]) / total)
        elif rng.random() < 0.08:
            # Needs nothing in the records explains: someone just wants to understand their pay, their 401(k),
            # their time off. Without these weeks the model only trusts behavior when a record backs it up.
            need = rng.choice(ANYONE)
        engage = float(rng.lognormal(0, 0.5))
        ev = []

        def add(kind, domain="", page="", text="", step=""):
            ev.append(dict(employee_id=e.employee_id, week_start=wk, timestamp=ts_in(wk, night),
                           event_type=kind, domain=domain, page=page, text=text, workflow_step=step))

        sp = "test" if wk >= TEST_START else "train"

        def phrase(k):
            return noisy(rng.choice(by_intent[sp][k]))

        # Background browsing, with or without a need: payday checks, and seasonal curiosity
        if rng.random() < (0.55 if s["payday_this_week"] else 0.35):
            add("login")
            for _ in range(rng.poisson(1.3)):
                d = "pay" if rng.random() < 0.45 else rng.choice(DOMAINS)
                add("page_view", d, f"{d}/home")
            seasonal = [("benefits", s["open_enrollment_days_left"] > 0, 0.9), ("tax", s["w2_season"], 0.6),
                        ("leave", s["december"], 0.4), ("retirement", s["december"] or s["w2_season"], 0.25)]
            for d, on, lam in seasonal:
                if on:
                    for _ in range(rng.poisson(lam)):
                        add("page_view", d, f"{d}/home")
            if rng.random() < 0.12:
                add("search", "", "search", phrase(rng.choice(INTENT_IDS)))
            if rng.random() < 0.10:
                d = rng.choice(DOMAINS); add("article_open", d, f"kb/{d}")
            if rng.random() < 0.015:
                k = rng.choice(INTENT_IDS); d = INTENTS[k]["domain"]
                add("workflow_start", d, f"tool/{k}"); add("workflow_abandon", d, f"tool/{k}", step="Review")
            if rng.random() < 0.006:
                add("chat", "", "chat", phrase(rng.choice(INTENT_IDS)))
        # Curious browsing: some weeks people click around one or two topics a lot with no need at all
        # (reading about benefits on a break, checking how the 401(k) works). Without this, the model
        # learns that several visits to one topic always means a need, and over-reacts to free play.
        if rng.random() < 0.10:
            add("login")
            for d in rng.choice(DOMAINS, size=int(rng.integers(1, 3)), replace=False):
                for _ in range(int(rng.integers(1, 4))):       # a light look: 1 to 3 views, rarely an article
                    add("page_view" if rng.random() < 0.85 else "article_open", d, f"{d}/home")
            if rng.random() < 0.25:
                add("search", "", "search", phrase(rng.choice(INTENT_IDS)))
        outcome, contacted = "", 0
        quiet = need != "none" and rng.random() < 0.30   # has the need, but does nothing visible this week
        if need != "none" and not quiet:
            v = INTENTS[need]
            d = v["domain"]
            add("login")
            for _ in range(rng.poisson(1.0 * engage) + int(rng.random() < 0.5)):
                dd = d if rng.random() < 0.7 else rng.choice(DOMAINS)   # people wander into neighboring topics
                add("page_view", dd, f"{dd}/{need if dd == d else 'home'}")
            for _ in range(rng.binomial(2, 0.35)):
                r = rng.random()
                k = need if r < 0.65 else (rng.choice(SIBLINGS[need]) if r < 0.9 and SIBLINGS[need] else rng.choice(INTENT_IDS))
                add("search", "", "search", phrase(k))
            for _ in range(rng.poisson(0.4)):
                add("article_open", d, f"kb/{need}")
            resolved = False
            if rng.random() < 0.33:
                add("workflow_start", d, f"tool/{need}")
                if rng.random() < (0.5 if need in COMPLEX else 0.2):
                    add("workflow_abandon", d, f"tool/{need}", step=STEP.get(need, "Review"))
                else:
                    add("workflow_complete", d, f"tool/{need}"); resolved = True
            if not resolved and rng.random() < ASK_CHAT[v["asks"]]:
                add("chat", "", "chat", phrase(need if rng.random() < 0.8 else rng.choice(SIBLINGS[need] or [need])))
            if not resolved and rng.random() < ASK_TICKET[v["asks"]] * min(1.6, engage):
                if sp == "train" and rng.random() < 0.3:
                    txt = rng.choice(v["ticket"])
                else:
                    txt = rng.choice(TICKET_WRAPS).format(p=rng.choice(by_intent[sp][need]))
                    txt = txt[0].upper() + txt[1:]
                add("ticket_open", d, "ticket", txt)
                contacted = 1
                opened = ev[-1]["timestamp"]
                hrs = float(rng.choice([4, 8, 20, 30, 52, 76], p=[0.15, 0.2, 0.25, 0.2, 0.12, 0.08]))
                tickets.append(dict(ticket_id=f"T{len(tickets) + 1:05d}", client_id=e.client_id, employee_id=e.employee_id, opened_at=opened,
                                    city=e.city, role_family=e.role_family, text=txt, category=need, domain=d,
                                    resolution_hours=hrs, resolved_how=rng.choice(["Agent answered", "Agent corrected record", "Sent self-service link"], p=[0.5, 0.3, 0.2]),
                                    satisfaction=int(rng.choice([2, 3, 4, 5], p=[0.1, 0.25, 0.4, 0.25]))))
            outcome = "self_service" if resolved else ("ticket" if contacted else "unresolved")
        elif quiet:
            outcome = "unresolved"
        events += ev
        # Behavior counts for the features table
        f = dict(client_id=e.client_id, employee_id=e.employee_id, week_start=wk, city=e.city, **s)
        for d in DOMAINS:
            f[f"visits_{d}"] = sum(1 for x in ev if x["event_type"] in ("page_view", "article_open") and x["domain"] == d)
            f[f"abandoned_{d}"] = sum(1 for x in ev if x["event_type"] == "workflow_abandon" and x["domain"] == d)
        f["searches"] = sum(1 for x in ev if x["event_type"] == "search")
        f["chats"] = sum(1 for x in ev if x["event_type"] == "chat")
        f["tickets_opened"] = sum(1 for x in ev if x["event_type"] == "ticket_open")
        f["need"] = need
        f["outcome"] = outcome or "no_need"
        feats.append(f)

events = pd.DataFrame(events).sort_values(["timestamp"]).reset_index(drop=True)
events.insert(0, "event_id", [f"EV{i:07d}" for i in range(len(events))])
events.to_csv(D / "app_events.csv.gz", index=False)
events[events.employee_id.str.startswith("E")].head(2000).to_csv(D / "app_events_sample.csv", index=False)
tickets = pd.DataFrame(tickets).sort_values("opened_at")
tickets.to_csv(D / "ticket_history.csv", index=False)

# Local ticket trends: tickets per 100 employees at the same client and site, by domain,
# over the previous 8 weeks (never including the current week, so nothing leaks from the future).
feats = pd.DataFrame(feats)
feats["week_start"] = pd.to_datetime(feats.week_start)
heads = emp.groupby(["client_id", "city"]).size()
tk = tickets.copy()
tk["week_start"] = pd.to_datetime(tk.opened_at).dt.to_period("W-SUN").dt.start_time
weekly = tk.groupby(["client_id", "city", "domain", "week_start"]).size().unstack("domain", fill_value=0)
weekly = weekly.reindex(columns=DOMAINS, fill_value=0)
full = []
for (cid, city), g in weekly.groupby(level=[0, 1]):
    g = g.droplevel([0, 1]).reindex(pd.to_datetime(WEEKS), fill_value=0)
    trend = g.shift(1).rolling(8, min_periods=1).sum().fillna(0) * 100 / heads[(cid, city)]
    trend["client_id"], trend["city"] = cid, city
    full.append(trend.rename_axis("week_start").reset_index())
trend = pd.concat(full).rename(columns={d: f"site_ticket_trend_{d}" for d in DOMAINS})
feats = feats.merge(trend, on=["client_id", "city", "week_start"], how="left")
for d in DOMAINS:
    feats[f"site_ticket_trend_{d}"] = feats[f"site_ticket_trend_{d}"].fillna(0).round(2)
feats["split"] = np.where(feats.week_start >= pd.Timestamp(TEST_START), "test", "train")
feats.to_csv(D / "features.csv.gz", index=False)
feats[feats.client_id == "C01"].sample(1500, random_state=1).sort_values(["employee_id", "week_start"]).to_csv(D / "features_sample.csv", index=False)

print("employee-weeks", len(feats), "| events", len(events), "| tickets", len(tickets))
print("weeks with a need: {:.1%}".format((feats.need != "none").mean()))
print(feats.need.value_counts().to_string())
print(feats.outcome.value_counts().to_string())

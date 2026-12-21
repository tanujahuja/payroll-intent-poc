"""Phase 4: build app/content.js from the same intent catalog and knowledge base the models use,
so the portal and the data never drift apart.

Each article gets a one-line summary and three steps written here, plus Halden's policy note
and tool from kb_articles.json. Search phrasings are included for the shell's plain search;
the text classifier replaces that search in a later build.
"""
import json
from pathlib import Path

from intents import INTENTS, DOMAINS, DOMAIN_LABELS

ROOT = Path(__file__).resolve().parent.parent
kb = {a["intent"]: a for a in json.load(open(ROOT / "data" / "kb_articles.json"))}

DOMAIN_INFO = {
    "pay": ("Pay statements, differentials and what's on your check", ["paycheck", "pay stub", "salary", "wages", "net pay", "check"]),
    "tax": ("W-4, W-2 and working across state lines", ["taxes", "irs", "withholding", "w2", "w4"]),
    "benefits": ("Health plans, eligibility and dependents", ["insurance", "medical", "dental", "vision", "coverage", "health"]),
    "retirement": ("401(k) choices, contributions and the match", ["401k", "retirement", "roth", "pension", "savings"]),
    "time": ("Timesheets, overtime and expenses", ["timesheet", "clock", "hours", "overtime", "reimbursement", "mileage"]),
    "leave": ("Time off, swaps and unpaid leave", ["pto", "vacation", "time off", "day off", "schedule", "shift"]),
    "life": ("Marriage, a new child or a move", ["married", "baby", "move", "address", "wedding", "child"]),
    "onboarding": ("Getting set up and getting paid", ["new hire", "bank", "direct deposit", "onboarding", "i9", "account"]),
}

ARTICLES = {
    "pay_change_explain": ("Paychecks change when deductions, hours or taxes change. Compare two pay statements line by line to see exactly what moved.",
        ["Open the pay statement comparison and pick the two paychecks.", "Look at the highlighted lines: deductions, taxes and hours.", "If a line looks wrong, report it from the same screen."]),
    "pay_shift_missing": ("Night and evening hours earn a differential on top of your rate. If it's missing, payroll can review and correct it.",
        ["Check your timesheet shows the right shift hours.", "Open a pay discrepancy review and pick the pay period.", "Payroll confirms and pays any missing amount on an off-cycle check."]),
    "comp_breakdown": ("Your pay is more than your hourly rate. The total compensation statement adds what Halden pays toward your benefits and retirement.",
        ["Open your total compensation statement.", "See your pay, Halden's share of premiums and the 401(k) match.", "Download a copy for your records."]),
    "w4_update": ("Your W-4 tells payroll how much federal tax to withhold. Update it after a life event or if you owe or get a large refund.",
        ["Open the W-4 update.", "Use the estimator to preview the effect on each paycheck.", "Submit; it applies from the next payroll."]),
    "tax_forms": ("Your W-2 and other tax documents live in the tax forms center.",
        ["Open the tax forms center.", "Pick the year and download your W-2.", "Request a corrected form if something is wrong."]),
    "multistate_tax": ("If you live in one state and work in another, your tax setup should reflect both.",
        ["Check your home address is current.", "Open work location and tax setup to review both states.", "Payroll updates your withholding from the next paycheck."]),
    "enrollment_choice": ("Open enrollment is your yearly chance to choose medical, dental and vision plans.",
        ["Open the plan comparison to see costs side by side.", "Pick your plans and who's covered.", "Review and submit before the deadline."]),
    "benefits_eligibility": ("What you can enroll in depends on your role, hours and start date.",
        ["Open your eligibility summary.", "See which plans you can join and when coverage starts.", "Enroll from the same page if your window is open."]),
    "dependent_change": ("After a marriage, birth or adoption you can add a dependent mid-year, within the life event window.",
        ["Open add a dependent and choose the life event.", "Enter their details and upload a certificate.", "Choose plans; HR confirms within a few days."]),
    "k401_roth_vs_trad": ("Traditional contributions lower your taxable pay today. Roth contributions are taxed now and can be tax-free later.",
        ["Open the contribution explainer.", "Enter a percentage to see the effect on each paycheck.", "Choose either type; Halden's match applies to both."]),
    "k401_change": ("You can raise, lower or pause your 401(k) contribution at any time.",
        ["Open contribution change.", "Set the new percentage and see your take-home pay.", "Save; it applies from the next pay period."]),
    "k401_match_vesting": ("Halden matches part of what you contribute. Vesting is how much of that match you keep if you leave.",
        ["Open the match and vesting summary.", "See this year's match and your vested percentage.", "Check when you'll be fully vested."]),
    "missed_punch": ("Forgot to clock in or out? Submit a correction and your manager approves it.",
        ["Open timesheet correction and pick the day.", "Enter the right time and a short reason.", "Your manager approves; it's paid on the next check."]),
    "overtime_rules": ("Overtime rules depend on your role and schedule.",
        ["Open the overtime explainer.", "See how your shifts count toward overtime.", "Check the overtime on your latest pay statement."]),
    "expense_claim": ("Claim mileage, training and other work expenses for reimbursement.",
        ["Open expense claim.", "Add the amount, date and a photo of the receipt.", "Submit; it's paid with your next paycheck."]),
    "pto_carryover": ("See your time-off balance, what you've planned and what carries into next year.",
        ["Open your time-off balance and planner.", "Check how many hours carry over past December 31.", "Book time off before hours expire."]),
    "unpaid_leave": ("If you're out of paid time off, you can request unpaid leave with your manager's approval.",
        ["Open the unpaid leave request.", "Choose dates and add a note for your manager.", "See how it affects your pay and benefits before you submit."]),
    "shift_swap": ("Swap a shift with a qualified coworker or request a day off.",
        ["Open schedule and swap request.", "Pick the shift and a coworker, or request the day off.", "Your charge nurse or manager approves it."]),
    "life_marriage": ("Getting married can change your benefits, taxes and name on file.",
        ["Open the marriage checklist.", "Add your spouse to benefits within the life event window.", "Review your W-4 and update your name if it changed."]),
    "life_child": ("Welcome to the family. Add your child to your benefits and review your tax withholding.",
        ["Open the new child checklist.", "Add your child within the life event window.", "Review your W-4 for the new dependent."]),
    "life_move": ("Moving changes your address and can change which state taxes apply.",
        ["Open address and tax location update.", "Enter your new address and move date.", "Payroll updates your state tax setup."]),
    "onboarding_tasks": ("Your first-week checklist: forms, documents and setup.",
        ["Open your onboarding checklist.", "Finish the tasks marked due soon first.", "Upload documents straight from your phone."]),
    "direct_deposit_setup": ("Get paid straight into your bank account on payday.",
        ["Open direct deposit setup in the app.", "Add your account securely; never send it by email or chat.", "Set it up before the payroll cutoff to be paid on payday."]),
    "bank_change": ("Changing where your pay goes? Timing matters around the payroll cutoff.",
        ["Open bank change.", "Add the new account and confirm it.", "See which paycheck the change applies to."]),
}

domains = [{"id": d, "label": DOMAIN_LABELS[d], "blurb": DOMAIN_INFO[d][0], "words": DOMAIN_INFO[d][1],
            "intents": [k for k, v in INTENTS.items() if v["domain"] == d]} for d in DOMAINS]
articles = {}
for k, v in INTENTS.items():
    summary, steps = ARTICLES[k]
    articles[k] = {"id": kb[k]["article_id"], "intent": k, "domain": v["domain"], "title": v["label"],
                   "summary": summary, "steps": steps, "policy": kb[k]["client_note"], "tool": v["tool"],
                   "phrasings": v["phrasings"]}

out = ROOT / "app" / "content.js"
out.write_text("// Generated by scripts/03_make_app_content.py from the intent catalog and Halden's knowledge base.\n"
               "window.CONTENT = " + json.dumps({"domains": domains, "articles": articles}, indent=1) + ";\n")
print("wrote", out, len(articles), "articles")

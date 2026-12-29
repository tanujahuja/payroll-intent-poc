"""The intent catalog: 24 employee intents across 8 domains.

Each intent has:
  domain     which of the 8 domains it belongs to
  label      plain-language name
  asks       how often people contact support about it: often / sometimes / rarely
  tool       the existing workflow the platform opens as the next step
  phrasings  how employees type it in search or chat (used to train the text classifier;
             split by phrasing into train and test, so the test uses wording the model never saw)
  ticket     sentences employees write when they open a ticket
"""

DOMAINS = ["pay", "tax", "benefits", "retirement", "time", "leave", "life", "onboarding"]
DOMAIN_LABELS = {
    "pay": "Pay", "tax": "Tax", "benefits": "Benefits", "retirement": "Retirement",
    "time": "Time and expenses", "leave": "Leave", "life": "Life events",
    "onboarding": "Onboarding and banking",
}

INTENTS = {
    "pay_change_explain": dict(domain="pay", label="Why this paycheck is different", asks="often",
        tool="Pay statement comparison", phrasings=[
            "why is my paycheck smaller", "why is my check lower this time", "paycheck less than usual",
            "net pay went down", "why did my pay change", "my take home pay dropped",
            "compare my last two paychecks", "pay stub different from last month", "smaller check this period",
            "why is my net pay lower in january", "deductions went up on my paycheck", "check is short this week",
            "what changed on my pay statement", "pay decreased for no reason"],
        ticket=["My last paycheck was noticeably smaller and I don't understand why.",
                "My net pay dropped compared to the previous period. Can someone explain the difference?"]),
    "pay_shift_missing": dict(domain="pay", label="Shift pay or overtime missing", asks="often",
        tool="Pay discrepancy review", phrasings=[
            "night differential not on my check", "missing night shift pay", "shift differential not paid",
            "overtime missing from paycheck", "didn't get paid for my night shifts", "where is my shift diff",
            "night diff missing", "not paid for overtime hours", "evening differential missing",
            "underpaid for night shifts", "shift premium not showing", "overtime not paid correctly"],
        ticket=["I worked several night shifts but the night differential is not on my pay statement.",
                "My overtime hours from last week are missing from my paycheck."]),
    "comp_breakdown": dict(domain="pay", label="Understand my total pay", asks="rarely",
        tool="Total compensation statement", phrasings=[
            "what is included in my compensation", "total compensation breakdown", "how much is my benefits worth",
            "explain my pay breakdown", "what does my employer pay for me", "full value of my compensation",
            "break down my salary and benefits", "how is my hourly rate calculated", "employer contributions explained",
            "total rewards statement"],
        ticket=["Can someone explain the full breakdown of my compensation, including what the hospital pays?"]),
    "w4_update": dict(domain="tax", label="Update tax withholding", asks="sometimes",
        tool="W-4 update with estimator", phrasings=[
            "how do i change my w4", "update tax withholding", "change federal withholding",
            "w-4 after getting married", "too much tax taken out", "adjust my withholding",
            "change my tax filing status", "fill out new w4", "withhold more tax",
            "withholding allowances", "update w4 form", "owe taxes every year how to fix"],
        ticket=["I need to update my W-4 but I'm not sure which options to choose.",
                "Too much federal tax is coming out of my check. How do I change my withholding?"]),
    "tax_forms": dict(domain="tax", label="Find or fill tax forms", asks="often",
        tool="Tax forms center", phrasings=[
            "where is my w2", "download w-2", "when will i get my w2", "tax forms for this year",
            "which tax forms do i need to fill", "get last year's w2", "w2 not received",
            "corrected w2", "print my tax form", "tax documents", "new hire tax forms", "state tax form"],
        ticket=["I haven't received my W-2 yet. Where can I find it?",
                "I need a copy of last year's W-2 for my loan application."]),
    "multistate_tax": dict(domain="tax", label="Tax when working in another state", asks="often",
        tool="Work location and tax setup", phrasings=[
            "i live in nj and work in pa", "taxed in two states", "state tax wrong state",
            "work in pennsylvania live in new jersey", "why am i paying pa tax", "reciprocal state tax agreement",
            "moved states which tax", "local wage tax philadelphia", "nonresident state tax",
            "do i pay tax in both states", "work location tax", "wrong state on my paycheck"],
        ticket=["I live in New Jersey and work in Philadelphia. I think the wrong state taxes are being taken out.",
                "I moved to another state and my paycheck still shows my old state tax."]),
    "enrollment_choice": dict(domain="benefits", label="Choose a plan at open enrollment", asks="often",
        tool="Plan comparison", phrasings=[
            "which health plan should i pick", "compare medical plans", "open enrollment options",
            "ppo vs hdhp", "benefits enrollment deadline", "difference between health plans",
            "how much will each plan cost me", "choose my benefits for next year", "is my plan changing next year",
            "open enrollment help", "dental plan options", "hsa or fsa"],
        ticket=["I need help choosing between the health plans before open enrollment closes.",
                "I started open enrollment but I'm confused about the plan options."]),
    "benefits_eligibility": dict(domain="benefits", label="What I'm eligible for", asks="sometimes",
        tool="Eligibility summary", phrasings=[
            "what benefits am i eligible for", "do part time nurses get dental", "when do my benefits start",
            "am i eligible for health insurance", "benefits for contractors", "new hire benefits start date",
            "do i qualify for benefits", "eligibility for vision", "benefits waiting period",
            "part time benefits", "what does my job get", "per diem benefits"],
        ticket=["I'm a new employee and I'd like to know which benefits I'm eligible for and when they start."]),
    "dependent_change": dict(domain="benefits", label="Add or remove a dependent", asks="sometimes",
        tool="Add a dependent", phrasings=[
            "add my wife to insurance", "add spouse to health plan", "add dependent mid year",
            "add my husband to benefits", "add newborn to insurance", "remove dependent",
            "how to add a dependent", "put my spouse on my plan", "add child to dental",
            "change coverage to family", "add dependent after marriage", "qualifying life event add spouse"],
        ticket=["I got married recently and need to add my spouse to my health insurance.",
                "How do I add my new baby to my benefits?"]),
    "k401_roth_vs_trad": dict(domain="retirement", label="Traditional vs. Roth 401(k)", asks="rarely",
        tool="Contribution explainer and calculator", phrasings=[
            "roth or traditional 401k", "difference between roth and traditional", "should i choose roth",
            "roth 401k vs pre tax", "pre tax or after tax retirement", "roth vs traditional taxes",
            "what is a roth 401k", "roth 401k explained", "traditional 401k tax benefit", "which 401k option"],
        ticket=["I'm stuck on the retirement step of enrollment. I don't understand Roth versus traditional."]),
    "k401_change": dict(domain="retirement", label="Change my contribution", asks="rarely",
        tool="Contribution change", phrasings=[
            "increase 401k to 8%", "change my 401k contribution", "stop 401k contributions",
            "how much should i contribute", "raise retirement contribution", "lower my 401k percentage",
            "change 401k amount", "max out 401k", "start contributing to 401k", "401k contribution limit"],
        ticket=["I want to change my 401(k) contribution but can't find where to do it."]),
    "k401_match_vesting": dict(domain="retirement", label="Employer match and vesting", asks="sometimes",
        tool="Match and vesting summary", phrasings=[
            "when am i vested", "what is the employer match", "401k match percentage",
            "vesting schedule", "do i keep the match if i leave", "how much does the hospital match",
            "employer contribution 401k", "match not showing", "fully vested", "vested balance"],
        ticket=["How much of the employer match am I vested in?"]),
    "missed_punch": dict(domain="time", label="Fix a missed clock-in or clock-out", asks="often",
        tool="Timesheet correction", phrasings=[
            "forgot to clock out", "missed punch", "forgot to clock in", "fix my timesheet",
            "timesheet correction", "missing hours on timecard", "didn't clock out after shift",
            "edit time punch", "my hours are wrong", "clock in error", "timecard missing a day",
            "how to correct my time"],
        ticket=["I forgot to clock out after my shift and now my hours are wrong.",
                "My timecard is missing a day I worked."]),
    "overtime_rules": dict(domain="time", label="How overtime is calculated", asks="sometimes",
        tool="Overtime explainer", phrasings=[
            "how is overtime paid on 12 hour shifts", "overtime rules", "when does overtime start",
            "8 and 80 overtime", "overtime rate", "is overtime after 40 hours", "double time rules",
            "holiday pay overtime", "how is overtime calculated", "overtime for nurses"],
        ticket=["Can someone explain how overtime is calculated for my 12-hour shifts?"]),
    "expense_claim": dict(domain="time", label="Submit an expense", asks="sometimes",
        tool="Expense claim", phrasings=[
            "mileage reimbursement", "submit an expense", "how to get reimbursed", "expense report",
            "travel between hospitals reimbursement", "parking reimbursement", "expense deadline",
            "reimburse my training course", "submit receipts", "contractor expenses"],
        ticket=["I drove between two sites last month. How do I submit my mileage?"]),
    "pto_carryover": dict(domain="leave", label="Time-off balance and year-end rules", asks="often",
        tool="Time-off balance and planner", phrasings=[
            "do my pto hours carry over", "use it or lose it pto", "how much pto do i have",
            "pto balance", "will i lose my vacation hours", "carryover limit", "pto at year end",
            "check my time off balance", "pto payout", "vacation hours expire"],
        ticket=["How many of my PTO hours will carry over into next year?"]),
    "unpaid_leave": dict(domain="leave", label="Unpaid leave", asks="sometimes",
        tool="Leave request (unpaid)", phrasings=[
            "leave without pay", "unpaid leave", "take time off without pay", "unpaid personal leave",
            "out of pto can i still take off", "lwop", "unpaid time off request", "leave of absence unpaid",
            "how does unpaid leave affect benefits", "request unpaid days"],
        ticket=["I'm out of PTO and need a week off. How do I request unpaid leave?"]),
    "shift_swap": dict(domain="leave", label="Swap a shift or request time off", asks="often",
        tool="Schedule and swap request", phrasings=[
            "swap my saturday shift", "trade shifts with coworker", "request a day off", "shift swap",
            "change my schedule", "pick up an extra shift", "request time off", "holiday schedule",
            "who can cover my shift", "schedule change request"],
        ticket=["I need to swap a shift next week but the request isn't going through."]),
    "life_marriage": dict(domain="life", label="Got married", asks="rarely",
        tool="Marriage checklist", phrasings=[
            "just got married what do i update", "got married what changes", "name change after marriage",
            "update marital status", "married now benefits", "marriage life event", "changed my last name",
            "newlywed what to update", "married update w4 and benefits", "after wedding paperwork"],
        ticket=["I just got married. What do I need to update in the system?"]),
    "life_child": dict(domain="life", label="New child", asks="sometimes",
        tool="New child checklist", phrasings=[
            "adding a newborn", "had a baby what do i need to do", "new baby benefits",
            "adoption benefits", "birth of child life event", "add baby to insurance deadline",
            "new child checklist", "parental leave and benefits", "baby born update dependents",
            "adopted a child"],
        ticket=["We just had a baby. What do I need to do for benefits and taxes?"]),
    "life_move": dict(domain="life", label="Moving, possibly to another state", asks="rarely",
        tool="Address and tax location update", phrasings=[
            "i'm moving to new jersey", "change my address", "moving to another state",
            "update home address", "moved what do i update", "relocating", "new address on paycheck",
            "moving out of state taxes", "address change form", "moving across the river to nj"],
        ticket=["I moved to a new address in another state. What do I need to update?"]),
    "onboarding_tasks": dict(domain="onboarding", label="Finish onboarding tasks", asks="sometimes",
        tool="Onboarding checklist", phrasings=[
            "what do i still need to do", "onboarding checklist", "i9 form", "new hire paperwork",
            "finish onboarding", "upload my documents", "onboarding tasks overdue", "first week to do list",
            "complete new hire forms", "i-9 documents"],
        ticket=["I'm a new hire and I'm not sure which onboarding tasks I still need to finish."]),
    "direct_deposit_setup": dict(domain="onboarding", label="Set up direct deposit", asks="sometimes",
        tool="Direct deposit setup", phrasings=[
            "how do i get paid by direct deposit", "set up direct deposit", "add bank account for pay",
            "will i get a paper check", "direct deposit form", "first paycheck direct deposit",
            "where do i enter my bank info", "get paid electronically", "pay card or direct deposit",
            "direct deposit not set up"],
        ticket=["I want to set up direct deposit before my first paycheck."]),
    "bank_change": dict(domain="onboarding", label="Change bank account", asks="often",
        tool="Bank change, with cutoff check", phrasings=[
            "new bank account", "change direct deposit account", "switch banks for paycheck",
            "update bank details", "change where my pay goes", "closed my bank account",
            "deposit to a different account", "split direct deposit", "change routing number",
            "when will my new bank account take effect"],
        ticket=["I changed my bank account. Will my next paycheck go to the new account?"]),
}

assert len(INTENTS) == 24
assert all(v["domain"] in DOMAINS for v in INTENTS.values())


# ---------------- more phrasings, written fresh (step 3 of free play) ----------------
# Casual, partial and misspelled the way people really type into a portal at 3 AM.
MORE_PHRASINGS = {
    "pay_change_explain": ["my pay dropped this time", "why did i get less money", "check is short compared to last time", "deductions went up why",
        "take home pay changed", "paid less this period", "why so many taxes on my check", "explain the difference on my paystub",
        "my net is way lower", "something off with my pay this week", "pay went down after the new year", "smaller paycheck no reason", "why is my direct deposit less", "paystub looks different"],
    "pay_shift_missing": ["didnt get paid for my night shifts", "shift diff missing again", "night premium not paid", "weekend differential not on stub",
        "worked nights but no extra pay", "my differential is wrong", "differential hours missing from pay", "underpaid for night hours",
        "overtime hours not on my check", "short on overtime pay", "the extra shift i picked up isnt there", "missing hours on paycheck", "they didnt pay my night rate", "nights paid at day rate"],
    "comp_breakdown": ["what does halden pay for my insurance", "my total pay including benefits", "full value of my job", "how much is my package worth",
        "employer contributions to my benefits", "total rewards statement", "how much do they pay toward health insurance", "breakdown of my salary and benefits",
        "what am i really making", "value of benefits plus pay", "how much is the company 401k match worth to me", "annual comp summary", "total compensation letter", "what does my employer contribute"],
    "w4_update": ["change my tax withholding", "too much federal tax taken out", "want less tax withheld", "fill out a new w4",
        "update filing status", "claim my dependents on w4", "withholding after having a baby", "w4 for two jobs",
        "i owe taxes every year how to fix", "more tax taken out please", "update w-4 married filing jointly", "exempt from withholding", "adjust withholding", "w4 calculator"],
    "tax_forms": ["need my w2 for taxes", "where can i find last years w2", "1099 or w2", "print my w2",
        "w2 not received", "lost my w2", "tax documents download", "when do w2s come out",
        "corrected w2", "w-2c", "my w2 has the wrong address", "get tax statement", "year end tax form", "w2 for my accountant"],
    "multistate_tax": ["paying tax to the wrong state", "moved states which taxes apply", "reciprocity between pa and nj", "work in ohio live in pennsylvania",
        "two state taxes on my check", "philly wage tax question", "local tax wrong", "state withholding after moving",
        "i work across state lines", "nonresident state tax", "do i owe new jersey tax", "change my work state for taxes", "city tax on my paycheck", "wrong state on my paystub"],
    "enrollment_choice": ["help me pick a medical plan", "which plan is cheapest", "hdhp or ppo for my family", "open enrollment is confusing",
        "best health plan for me", "compare dental options", "cost of each plan per paycheck", "what changed in benefits next year",
        "enroll in benefits for next year", "deadline to pick benefits", "should i switch plans", "plan comparison", "deductible comparison", "benefits choices 2027"],
    "benefits_eligibility": ["am i eligible for benefits", "do contractors get insurance", "when can i enroll", "benefits for part time staff",
        "waiting period for insurance", "do i qualify for dental", "eligible for vision", "benefits start date",
        "can per diem get benefits", "who is eligible for the hsa", "benefits for new employees", "am i covered yet", "eligibility for health plan", "can i get benefits as agency staff"],
    "dependent_change": ["add my newborn to insurance", "put my kid on my plan", "remove my ex from insurance", "drop spouse from coverage",
        "add my partner to benefits", "son aging out of coverage", "add stepchild to plan", "change coverage to family",
        "take someone off my plan", "add dependent after wedding", "remove dependent", "update dependents", "cover my husband", "add baby to health insurance"],
    "k401_roth_vs_trad": ["is roth better than pretax", "roth vs regular 401k", "should i do roth or traditional", "after tax 401k vs pretax",
        "difference roth 401k", "which 401k type", "roth contribution pros and cons", "pretax or roth",
        "roth or traditional for retirement", "choose roth", "tax now or later 401k", "roth option in our plan", "what is a roth 401k", "traditional 401k vs roth"],
    "k401_change": ["raise my 401k", "lower my retirement contribution", "contribute more to retirement", "change 401k percent",
        "pause my 401k", "max out 401k", "start contributing to 401k", "401k deferral change",
        "update retirement savings amount", "increase to 10 percent", "how do i change my contribution", "stop retirement deductions", "catch up contributions", "401k percentage"],
    "k401_match_vesting": ["how much does halden match", "am i fully vested", "vesting percent", "when does the match vest",
        "company match 401k", "do i lose the match if i leave", "vested balance", "match schedule",
        "employer 401k contribution", "how vesting works", "years until vested", "match formula", "is the match immediate", "vesting for part time"],
    "missed_punch": ["forgot to punch out", "didnt clock in this morning", "missing punch on timecard", "timesheet missing a shift",
        "kronos missing my clock out", "forgot to badge out", "my hours are wrong on timesheet", "fix a missed punch",
        "punch correction", "forgot to clock out last night", "time card error", "clocked in late by mistake", "edit my timesheet", "missed clock out yesterday"],
    "overtime_rules": ["when do i get overtime", "is overtime after 40 hours", "overtime on 12s", "how is ot calculated",
        "double time rules", "overtime for night shift", "do holidays count for overtime", "overtime rate",
        "why wasnt this overtime", "ot after 8 hours", "overtime policy", "time and a half rules", "overtime for part time", "how many hours before overtime"],
    "expense_claim": ["get paid back for mileage", "reimburse my parking", "submit receipts", "expense for training course",
        "claim travel costs", "mileage between sites", "how long to submit expenses", "expense deadline",
        "reimbursement form", "paid for scrubs can i expense", "conference costs reimbursement", "upload receipt", "expense not submitted", "file an expense"],
    "pto_carryover": ["will i lose my vacation hours", "how much pto rolls over", "pto expiring", "use my pto before year end",
        "vacation balance", "pto rollover limit", "carry over vacation", "time off balance",
        "pto cap", "how many hours can i keep", "pto at end of year", "lose pto", "accrued pto", "check my vacation days"],
    "unpaid_leave": ["take a leave of absence", "time off without pay", "personal leave unpaid", "leave of absence request",
        "can i take a month off", "unpaid time off policy", "lwop", "extended leave",
        "leave without pay effect on benefits", "sabbatical", "unpaid family leave", "how to request unpaid leave", "time off with no pay", "leave of absence and insurance"],
    "shift_swap": ["trade a shift", "swap shifts with someone", "give away my shift", "pick up an open shift",
        "request off next friday", "change my schedule", "cover my shift", "switch my night shift",
        "schedule change request", "shift trade request", "need a day off", "request time off", "swap my weekend", "find someone to cover"],
    "life_marriage": ["got married last week", "changing my last name", "newly married checklist", "what to update after wedding",
        "marriage and benefits", "update marital status after wedding", "name change on paycheck", "married now what",
        "wedding benefits changes", "just married", "update my name", "spouse benefits after marriage", "marriage certificate upload", "after getting married"],
    "life_child": ["having a baby what do i do", "baby born yesterday", "maternity what to update", "new child checklist",
        "adopted a child", "birth of child benefits", "add baby", "paternity leave and benefits",
        "newborn insurance deadline", "had twins", "new dependent baby", "baby on the way", "child born", "after having a baby"],
    "life_move": ["moving next month", "new address", "change address on paycheck", "moved to a new house",
        "update my mailing address", "relocating to another state", "moved out of state", "address change",
        "i moved", "new home address", "moving to new york", "change of address form", "update residence", "moved apartments"],
    "onboarding_tasks": ["what forms do i need to fill", "new employee tasks", "finish my onboarding", "i9 documents",
        "first week paperwork", "policy acknowledgment", "what is left to complete", "new hire forms",
        "onboarding not done", "complete my profile", "start date paperwork", "new hire w4", "onboarding steps", "documents for new job"],
    "direct_deposit_setup": ["set up my bank for pay", "direct deposit form", "how to get paid to my bank", "i got a paper check",
        "enter my bank account", "start direct deposit", "paycard or direct deposit", "first paycheck direct deposit",
        "add direct deposit", "no direct deposit yet", "get my pay deposited", "routing number for pay", "direct deposit setup new hire", "how do i stop paper checks"],
    "bank_change": ["changed my bank", "new account for my paycheck", "update direct deposit", "switching banks",
        "closed my bank account", "deposit to new bank", "change where my pay goes", "split deposit between accounts",
        "update routing number", "new bank details", "when will new bank take effect", "my old account is closed", "change account for pay", "bank change"],
}
for _k, _extra in MORE_PHRASINGS.items():
    INTENTS[_k]["phrasings"] = list(INTENTS[_k]["phrasings"]) + _extra

# Where-is-my-pay questions (found in free play: "salaryy where sept?" was read as off-topic)
for _k, _extra in {
    "pay_change_explain": ["where is my salary", "salary not received this month", "my pay didnt come in", "where is my paycheck",
                           "salary for september", "havent been paid yet", "when will my salary come", "salary amount wrong this month"],
}.items():
    INTENTS[_k]["phrasings"] = INTENTS[_k]["phrasings"] + _extra

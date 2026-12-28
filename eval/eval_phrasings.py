"""Wording used only by the evaluation runs. Never seen in training.

Written separately from scripts/intents.py and scripts/out_of_scope.py, in a different voice:
longer, chattier, the way someone types when annoyed or unsure.
"""
NEED = {
    "pay_change_explain": ["hey why does this weeks check look so much smaller than the one before", "my take home dropped like 200 bucks what happened", "can someone explain the numbers on my latest pay", "paycheck changed and nobody told me why", "i think my pay is lower than it should be this time"],
    "pay_shift_missing": ["i worked three nights and dont see the night extra on my check", "pretty sure my night shift premium got left off", "where is my differential for the overnights", "the extra I get for nights isnt showing up", "pay doesnt match the night shifts i worked"],
    "comp_breakdown": ["how much is halden actually spending on me including insurance", "i want to see everything i get not just salary", "whats my whole compensation worth", "show me pay plus benefits together", "what does the company contribute on top of my wages"],
    "w4_update": ["i think too much tax is coming out of each check", "how do i get less federal taken out", "need to redo my tax withholding form", "want to update how much tax they hold", "my withholding is off after the wedding"],
    "tax_forms": ["i need last years tax form for my accountant", "cant find my w2 anywhere", "where do i download my tax paperwork", "has my w2 been sent yet", "need a copy of my wage statement for taxes"],
    "multistate_tax": ["they are taking taxes for the wrong state", "i live in jersey but work in philly which state do i pay", "do i pay tax in both states now", "state tax on my stub looks wrong since i moved", "how does tax work if i live and work in different states"],
    "enrollment_choice": ["not sure which medical plan to choose for next year", "help me compare the health plans", "which insurance option is cheaper for a family of three", "trying to decide on benefits before the deadline", "what are my plan choices this enrollment"],
    "benefits_eligibility": ["do i even qualify for health insurance here", "when will my benefits kick in", "can someone on my status get dental", "am i allowed to sign up for benefits", "what benefits come with my job"],
    "dependent_change": ["i need to put my new wife on my insurance", "how do i get my baby on my health plan", "taking my ex off my coverage", "my son is turning 26 what happens to his coverage", "add my partner to my benefits please"],
    "k401_roth_vs_trad": ["should my retirement money go in roth or the regular one", "trying to understand roth versus pre tax", "which 401k option is smarter for me", "is roth worth it at my age", "explain the two 401k types"],
    "k401_change": ["i want to save more for retirement each paycheck", "how do i bump my 401k up", "need to lower what goes to my 401k for a while", "change the percent i put into retirement", "turn on my retirement contributions"],
    "k401_match_vesting": ["how much does the hospital put into my 401k", "if i quit do i keep the company money", "when do i own the match", "what percent of the match is mine now", "explain the vesting thing"],
    "missed_punch": ["i forgot to clock out last night after my shift", "the time clock didnt take my badge this morning", "my timecard is missing hours from tuesday", "how do i fix a missed clock in", "never punched out yesterday"],
    "overtime_rules": ["how does overtime work with 12 hour shifts here", "why didnt i get overtime for working 44 hours", "when does time and a half start", "is overtime by the day or by the week", "explain how my extra hours get paid"],
    "expense_claim": ["how do i get my mileage paid back", "i paid for a class out of pocket how do i get reimbursed", "where do i turn in receipts", "is there a deadline for expense reports", "need to claim my parking costs"],
    "pto_carryover": ["am i going to lose vacation at the end of the year", "how many hours of pto roll over", "should i use my time off before december 31", "how much vacation do i have left", "what happens to unused pto"],
    "unpaid_leave": ["can i take a few weeks off without pay", "how does unpaid leave affect my insurance", "need time away but im out of pto", "requesting a leave of absence", "what happens if i take leave without pay"],
    "shift_swap": ["can i trade my saturday with someone", "need someone to cover my shift next week", "how do i request a day off", "swap nights with a coworker", "change my schedule for the holiday"],
    "life_marriage": ["just got married what do i need to change", "updating my name after the wedding", "what should i do at work now that im married", "married last weekend checklist", "my marital status changed"],
    "life_child": ["we just had a baby what do i need to do", "adopting a child what benefits change", "newborn arrived what forms do i need", "having a kid next month what should i update", "baby is here now what"],
    "life_move": ["im moving next month how do i change my address", "just bought a house need to update my info", "relocating to another state soon", "new address where do i update it", "moved and need to change my home address"],
    "onboarding_tasks": ["im new what forms do i still have to do", "how do i finish my new hire stuff", "what paperwork is left for my start", "my onboarding says incomplete", "first week what do i need to fill out"],
    "direct_deposit_setup": ["i got a paper check how do i get it deposited instead", "set up my pay to go to my bank", "how do i add direct deposit as a new hire", "where do i put my bank info for pay", "i want my pay in my checking account"],
    "bank_change": ["i switched banks how do i update my pay", "my old account is closed where will my check go", "change the account my pay goes into", "new bank need to update deposit info", "when does a new bank account start getting my pay"],
}
OFF_TOPIC = ["my pager keeps beeping for no reason", "how do i reserve a conference room", "the coffee machine on 3 is broken",
             "who do i call about a broken bed in room 4", "is there a holiday party this year", "wifi password for staff",
             "how to print from my phone", "can i bring my dog to work", "lunch menu today", "jjjjjj", "ok thanks bye",
             "what time does the pharmacy close", "my monitor is blank", "where do i get a new badge", "rain tomorrow?"]

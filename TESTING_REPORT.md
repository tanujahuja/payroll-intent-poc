# Testing report: free play, random sessions and AI-employee testers

Dec 28, 2026 · Tanuj Ahuja

All data is fabricated. Raw results: [`eval/results/`](eval/results/). Every session's actions and scores are in `random_sessions.json`, the headline numbers in `random_sessions_summary.json`, and the six AI-employee sessions (sealed scenario, actions, notes) in [`eval/agent/sessions/`](eval/agent/sessions/).

## Latest results, after the free-play fixes

After fixing two flaws that hands-on free play exposed, the same 300 random sessions (same seed) now show the hidden need predicted in 71% of sessions, up from 35%, while just-browsing sessions stay quiet 94% of the time. The sections below describe the first round, which led to these fixes.

| Measure (300 random sessions) | First round | Now (with the language model) |
| --- | --- | --- |
| Hidden need predicted by the model | 35% | 71% |
| … when the need fits their situation | 82% | 89% |
| … when nothing in their situation supports it | 20% | 65% |
| Cards the model raised that were the right need | 59% | 86% (177 of 205) |
| Sessions with a wrong suggestion | 20% | 10% |
| Just-browsing sessions that stayed quiet | 87% | 94% |
| Median actions until predicted | 3 | 2 |
| Off-topic searches that moved any score | 18 of 198 | 0 of 198 |
| Assistant answered the hidden need when asked | 79% | 96% |

The two flaws were these. A search about adding a dependent raised an unrelated pay prediction, because one signal counted searches regardless of topic; I removed it, and a clearly worded search now combines with the person’s situation (their words as the evidence, the weekly model as the prior). And heavy browsing with nothing in the records never moved the model, because almost every simulated need started with a record; I added needs that nothing in the records explains, made the “just curious” weeks lighter, and the watch panel now shows a topic-level line (“Something about Pay, not sure which yet”) when browsing points to a topic before a specific need.

Two honest caveats. The bar for when a search counts as clearly worded (off-topic under 35%, and a need of at least 40% or a topic of at least 25%) was first set while looking at this test’s own off-topic lines, so the off-topic result is slightly optimistic. And the offline benchmark moved the other way: precision 75% (was 78%) and recall 30% (39% after the text fixes, 35% once the no-need browsing weeks were added), because the needs I added are harder to predict from a week of data, even though they make free play far more realistic.

Since then, typed text is read by a small language model (MiniLM, 23 MB, int8, running in the browser with no GPU) with a classifier head trained on our phrasings, blended with the letter-level model, after a spelling cleanup that turns “Wwwhere is my seleryy” into “where is my salary” and strips junk glued onto words. On phrasings written separately from training it names the right need 97% of the time (94% before), 96% with heavy typos (91% before), and catches 96% of off-topic text. Rerunning the 300 sessions kept prediction at 71% and quiet browsing at 94%, raised the assistant’s answer rate from 86% to 96%, and no off-topic search moved a score (18 of 198 before). The hide-your-intent test mode is retired: the portal is now pure free play.

## Why I tested it this way

The honest result is that the platform anticipated the hidden need in about one in three free-play sessions, rising to four in five when the need fit the person’s situation, and it stayed quiet in 87% of sessions where the person had no need at all.

I was worried, more than anything, that a demo where I script every click would look like a set of rules dressed up as a model, because if I already know the answer the portal will always look clever. To that end, the question I wanted to answer was simple: if someone uses the portal the way a real employee does, vague, distracted, searching for the cafeteria in between, does the model still work out what they came for, and does it keep quiet when there is nothing to work out?

So I tested it in three ways that do not depend on me. A tester can hide their need from the platform and get a scorecard at the end, 300 scripted sessions pick a random need and behave randomly around it, and an AI agent playing six different hospital employees invents its own reasons for visiting, writes them down in a sealed file, and only then starts clicking.

## Setup

| Test | What the tester knows | What it measures |
| --- | --- | --- |
| Hide-your-intent mode (in the portal) | Their own need, picked from a list or “none” before signing in | Actions until the need is predicted, wrong suggestions, steps where it stayed quiet. Behind-the-scenes panel is sealed until “End test” |
| 300 random sessions (scripted) | A random need (or none, 1 in 5), a random level of directness, 4 to 10 actions, typos, off-topic searches, sometimes a fitting life event | Same as above, across 4 employees and 3 dates |
| 6 AI-employee sessions | Only the employee screen, through a text driver. Scenario invented by the agent and sealed before the first click | Whether and when the portal anticipated it, what felt wrong, a 1 to 10 “it got me” rating |

A few choices keep this honest. The wording used in the tests (24 needs × 5 phrasings, plus 15 off-topic lines like “my pager keeps beeping”) was written separately from the training phrasings, in a chattier voice, and the model never saw it. The scripted sessions click and type in the real page; scoring only reads the cards a person would have seen. The AI tester was told not to open any code, models or eval files, and was told to be vague, wander and pick scenarios for realism rather than for what it thought the portal would handle.

A card counts as **predicted** only if the model raised it (alone or together with a rule). Deadline and life-event rules showing the right card are counted separately, because that is not prediction.

Side note: the first 60-session trial showed people clicking around with no need got a confident card about half the time. The training data had no weeks of “just curious” browsing, so the model learned that several looks at one topic always means a need. I added those weeks (about 10% of person-weeks), retrained, and offline precision held at 78%. The numbers below are after that fix.

## Findings from 300 random sessions

The model predicted the hidden need in 35% of the 248 sessions that had one, but that average hides the real story: it got 82% when the need fit the person’s situation and 20% when the need came out of nowhere.

| Measure | Result |
| --- | --- |
| Need predicted by the model (all 248) | 35% |
| … when the need fits their situation (60) | 82% |
| … when nothing in their records supports it (188) | 20% |
| Need in the top 3 being watched at the end | 61% |
| Median actions until predicted | 3 (sessions averaged 7) |
| Sessions with a predicted card where it was the right need | 86 of 123 (70%) |
| Just-browsing sessions that stayed quiet (52) | 87% (92% leaving out cards their records already pointed to) |
| Off-topic searches that moved any score by over 1 point | 18 of 198, all from 2 of the 15 phrasings |
| Assistant answered the hidden need when asked (81) | 79% |

A few things stand out to me. Firstly, being more direct helps but less than I expected: 26% when only a quarter of what someone does relates to the need, 41% when most of it does, which is what you want, because nobody should have to perform their need to be helped. Secondly, the misses are concentrated: needs with a strong situational signal (benefits eligibility, missed punches, W-4 after a life change, moves across state lines) were caught 57 to 83% of the time, while Roth versus traditional 401(k), onboarding tasks for tenured staff, PTO carryover and direct deposit were never caught from behavior alone. More often than not, that is the model refusing to guess, not failing to see.

Thirdly, the wrong suggestions are near misses, not random ones. The most common were plan choice shown as eligibility (6), W-2 questions shown as multi-state tax (4) and a move shown as multi-state tax (4): the right topic, the neighbouring need. The two off-topic lines that slipped past the scope gate (“my pager keeps beeping”, “can i bring my dog to work”) moved scores in 18 searches, which is the gate’s 87% catch rate showing up exactly as measured offline.

In essence, the model behaves like a cautious colleague: when someone’s situation and behavior point the same way it acts within about three actions, and when they don’t it mostly watches.

## Findings from six AI-employee sessions

The model predicted the main need in 2 of 6 sessions within two actions and a secondary need in a third, rules or a chained life-event card handled 2 more, the no-need session stayed free of predicted cards, and in one it confidently guessed the wrong need.

| Session | The agent’s sealed scenario | What happened | Rating |
| --- | --- | --- | --- |
| Dana, Dec 18 | Night nurse, check felt light after extra Thanksgiving nights; also garage parking | Parking search ignored. Opening Pay took missing night pay from 39% to 69% and showed a card with $96 owed; she sent it for review. The assistant answered “overtime” with the differential again | 7/10 |
| Marcus, Sep 16 | Married on Saturday; wants his wife on his plan; starts by searching “emergancy contact” | Marriage recorded, the 30-day deadline card showed at once (rule). The model reached 90% on adding a dependent only later. Cost question unanswered | 7/10 |
| Alex, Dec 18 | New hire, no need, just poking around (cafeteria, Wi-Fi, payday) | No predicted card. Two new-hire cards from records (paper check, onboarding) stayed, and answered payday by accident. Assistant gave W-2 info for “when is payday” | 5/10 |
| Jordan, Nov 20 | Lives in NJ, works in Philadelphia, worried both states’ tax is withheld; also a VPN problem | VPN search ignored. After one search on “nj pa tax both” and a click, the model was at 88% and showed the multi-state card. The form showed no actual withholding | 3/10 |
| Dana, Sep 16 | Needs 3 to 4 weeks off in October to care for her mother; worried about FMLA and insurance | Model predicted PTO carryover at 80%: wrong need, right neighbourhood. No content on caregiver or FMLA leave | 2/10 |
| Marcus, Dec 18 | Bonus take-home felt like 40% tax; wonders about putting some in the 401(k); cafeteria on Christmas | Bonus chain card explained the 22% withholding and net amount. After a 401(k) search the model predicted changing contributions (68%, then 81%) | 6/10 |

What I take from this is two-fold. Firstly, the part I was most anxious about held up: none of the four off-topic detours (parking, cafeteria, VPN, Wi-Fi) moved a score, and the new hire with no need got no predicted card at all. Secondly, the low ratings are mostly about what happens after the prediction, not the prediction itself: Jordan’s card was right within two actions but the form behind it said nothing about his actual withholding, and Dana’s leave question exposed a content gap (no caregiver or FMLA article) that the model then papered over with the nearest thing it knew.

The agent’s own notes are worth reading for tone. It called the stale “7 days left to add your spouse” card on Marcus’s December home page unsettling, which is a fair point about how long a life-event card should live.

## What broke and what I changed

| Found by | Problem | Status |
| --- | --- | --- |
| 60-session trial | Curious browsing with no need triggered a confident card about half the time | Fixed: added no-need browsing weeks to training and retrained (wrong-card sessions 56% to 8% in the trial) |
| AI tester, Dana Sep 16 | No content for caring for a family member (FMLA), so the model fell back to PTO carryover | Open: add a caregiver leave need and article |
| AI tester, Dana Dec 18 | Assistant answered an overtime question with the night differential text, because her context pins that need | Open: let a clear new question override the pinned need |
| AI tester, Jordan | The multi-state card was right, but the form showed no actual withholding by state | Open: show current state withholding in the form |
| AI tester, Marcus Dec 18 | Spouse deadline card still showing months after the marriage | Open: check when life-event cards should expire |
| AI tester, Alex | Assistant answered “when is payday” with W-2 information | Open: payday has no article; add one |
| AI tester, s1 and s2 | The test driver crashed on buttons inside the assistant panel | Fixed in the driver (not the portal) |
| Random sessions | 2 of 15 off-topic phrasings got past the scope gate | Known: matches the 87% catch rate measured offline |

Most of the open items are about content and follow-through after a correct prediction, not the prediction itself. Rather than chase thousands of permutations, I drew a line: every suggestion now ends in a hand-off screen that names what was anticipated, where it goes (a self-service workflow, an AI agent or a specialist) and the context that travels with it, and the outcome that comes back is the label that closes the loop. The workflows themselves are out of scope for this proof of concept, which is about personalization and anticipation.

## Limits and next steps

These results come from a demo built on fabricated data, so they show how the model behaves, not how it would perform at ADP. Three limits matter most. The scripted sessions pick needs uniformly, which is harsher than real life, where needs follow situations; the 82% versus 20% split is the honest way to read that. Six AI sessions from one agent are a handful of stories, not a sample, even though each scenario was sealed before the first click. And the model is weekly by design, so it sees a session as part of a week, not a conversation.

1. Hand the follow-through gaps above to the teams that own each workflow, using the hand-off context packet as the contract between the platform and them.
2. Run 20 or more AI-employee sessions across fresh agents, so no agent carries the portal’s layout from one session to the next.
3. In a real pilot, replace these proxies with the measures that matter: tickets avoided per 1,000 employees, time to resolution, and how often people dismiss a card.

Everything here can be rerun from the repository: `eval/run_random_sessions.py` for the scripted sessions, and `eval/agent/portal.py` with the sealed scenario files in `eval/agent/sessions` for the AI tester ([repository](https://github.com/tanujahuja/payroll-intent-poc)).

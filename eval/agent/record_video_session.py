import asyncio
from lib import *
LX, LY = 238, 968
async def main():
    async with async_playwright() as p:
        r = Rec("tester"); await r.start(p); pg = r.pg
        r.mark("S0 start"); await r.wait(0.6)
        await r.click("[data-pid=E0007]", 0.7); await r.wait(0.2)
        await r.click("[data-date='2026-12-18']", 0.5); await r.wait(0.2)
        await r.click("#enter", 0.5)
        await r.hl("#watch")
        await r.label("Sign-in · records only", "Night hours paid without the differential → 36%. Below the 50% bar, so nothing is shown", LX, LY)
        await r.until(7.5); await r.unlabel(); await r.hl()

        r.mark("S1 vague search"); await r.type_words("#q", "check wrong", 0.16); await r.wait(0.2)
        await pg.keyboard.press("Enter"); await r.wait(0.6)
        await r.hl("#watch")
        await r.label("Two vague words + her records", "36% → 83%. Over the 50% bar: a prediction is now ready for her", LX, LY)
        await r.until(14.5); await r.unlabel(); await r.hl()

        r.mark("S2 life punch"); await r.click("#tabLife", 0.6); await r.wait(0.3)
        await r.label("Life happens", "She forgot to clock out last night. Her timecard now shows an open punch", LX, LY)
        await r.click("[data-life=punch]", 0.6); await r.wait(0.4)
        await r.click("#tabLog", 0.6); await r.wait(0.2)
        await r.hl("#watch")
        await r.label("A rule fires, and the model rethinks", "Missed punch = a deadline card, not a guess. It could also explain the short check: 83% → 56%", LX, LY)
        await r.until(25.0); await r.unlabel(); await r.hl()

        r.mark("S3 reads"); await r.click("button.hit[data-arg=pay_change_explain]", 0.8); await r.wait(0.8)
        await r.hl("#watch")
        await r.label("Behavior decides", "She goes to read about her paycheck, not her timecard: back up to 73%", LX, LY)
        await r.until(31.5); await r.unlabel(); await r.hl()

        r.mark("S4 why"); await r.click("#irec-article .rec.pred summary", 0.7); await r.wait(0.3)
        await r.hl("#irec-article .rec")
        await r.label("Why am I seeing this?", "Her night hours, what she searched and looking at Pay. Every signal is explainable", LX, LY)
        await r.until(37.5); await r.unlabel(); await r.hl()

        r.mark("S5 handoff"); await r.click("#irec-article [data-act=tool]", 0.7); await r.wait(0.6)
        await r.label("Hand-off", "The platform's job ends here. Need, signals and context go to the payroll correction workflow", LX, LY)
        await r.move_to(".ho .pk", 1.0); await r.until(44.5)
        await r.click("#tmDone", 0.7); await r.wait(0.4)
        await r.hl("#log li:first-child")
        await r.label("The loop closes", "The outcome comes back as a label the model learns from", LX, LY)
        await r.until(49.5); await r.unlabel(); await r.hl()

        r.mark("S6 off topic"); await r.click("#fab", 0.7); await r.wait(0.3)
        await r.type_words("#chatIn", "cafeteria open christmas?", 0.14); await pg.keyboard.press("Enter"); await r.wait(0.8)
        await r.hl("#watch")
        await r.label("Nothing happens", "Not a pay or HR question: ignored, no score moves. It offers the open clock-out instead", LX, LY)
        await r.until(57.0); await r.unlabel(); await r.hl()
        await r.label("One session", "Quiet when unsure · rules for deadlines · predictions from behavior · a clean hand-off", LX, LY)
        await r.until(62.0); r.mark("end")
        out = await r.stop(); print(out, r.errs)
asyncio.run(main())

"""Text that is not a pay, tax, benefits, time, leave or onboarding need.

The text classifier learns these as an "other" class, so off-topic, chit-chat and
gibberish searches are recognised and never move the anticipation scores.
Written separately from the need phrasings. Split 75/25 into train and test
before any training, like the need phrasings.
"""
import random

OTHER = {
    "it_and_access": [
        "my vpn won't connect", "vpn is down", "my laptop vpn is not working", "reset my email password",
        "outlook keeps crashing", "can't log into epic", "epic is frozen again", "my badge doesn't open the door",
        "printer on 4 west is jammed", "need a new monitor", "teams audio not working", "wifi in the break room is slow",
        "how do i install citrix", "my phone won't sync email", "two factor code never arrives", "computer is really slow today",
        "pager is not receiving pages", "need access to the shared drive", "zoom link not working", "locked out of my workstation",
        "how to connect to guest wifi", "my keyboard is broken", "screen keeps flickering", "need admin rights on my laptop",
    ],
    "facilities_and_site": [
        "where is the cafeteria", "parking garage is full", "how do i get a parking pass", "elevator b is out of order",
        "the ac in the nurses station is broken", "where can i park overnight", "lost and found location", "shuttle schedule to the main campus",
        "locker room key", "who do i call about a leak", "room 312 is too cold", "where is the employee entrance",
        "vending machine took my money", "is the gym open on weekends", "where do i drop off scrubs", "fire drill schedule",
    ],
    "clinical_and_work": [
        "patient chart won't load", "how do i chart a med pass", "code blue protocol", "where are the iv pumps",
        "supply room is out of gloves", "how to order lab tests", "who is on call for cardiology", "infection control policy for masks",
        "floor census today", "handoff report template", "how to page the charge nurse", "restock crash cart",
        "need a translator for a patient", "where is the pyxis machine", "sepsis bundle checklist", "discharge paperwork for patients",
    ],
    "chit_chat": [
        "hi", "hello", "hey there", "thanks", "thank you so much", "ok", "cool", "lol", "good morning", "bye",
        "who are you", "are you a robot", "what can you do", "test", "testing 123", "how are you", "nice",
        "you are great", "never mind", "hmm", "what's up", "anyone there", "yo", "sup",
    ],
    "random_world": [
        "weather tomorrow", "who won the game last night", "best pizza near me", "what time is it", "tell me a joke",
        "how tall is mount everest", "traffic on i-71", "recipe for banana bread", "stock price of apple", "movie times tonight",
        "what is the capital of france", "how to fix a flat tire", "is the mall open today", "song lyrics", "dog food recommendations",
        "flights to orlando", "how many ounces in a cup", "news today", "translate hello to spanish", "best running shoes",
    ],
    "gibberish": [
        "asdf", "asdfgh jkl", "qwerty", "xxxx", "aaaaaa", "jjjj kkk", "zxcvbnm", "lkjhg", ".....", "????",
        "123456", "abc", "blah blah", "sdfsdf sdf", "hjkl", "mnbvc", "fff", "qqq www", "ppp", "ghgh",
    ],
}

def split(seed=21):
    rows = []
    rng = random.Random(seed)
    for group, items in OTHER.items():
        items = items[:]
        rng.shuffle(items)
        n_test = max(2, round(len(items) * 0.25))
        rows += [{"text": t, "intent": "other", "group": group, "split": "test" if i < n_test else "train"} for i, t in enumerate(items)]
    return rows

if __name__ == "__main__":
    import pandas as pd
    df = pd.DataFrame(split())
    df.to_csv("data/other_phrasings.csv", index=False)
    print(df.groupby("split").size().to_dict(), "out-of-scope phrasings")

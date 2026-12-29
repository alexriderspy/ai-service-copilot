"""Chapter 3a: make ~2,000 labelled training emails without any API.

In a real project you'd label a few thousand of the client's past emails
(their support team already knows the right answers). Here we generate
realistic ones from templates: many phrasings per intent, random customers,
order numbers, bike models, greetings and typos.

Output: artifacts/classifier_data/{train,val,test}.jsonl  ({"text", "label"})

Run:  python 03_classifier/generate_emails.py
"""

import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from common.config import CLASSIFIER_DATA, INTENTS  # noqa: E402

random.seed(7)
EMAILS_PER_INTENT = 340

MODELS = ["CX-100", "CX-200", "CX-300", "CX100", "cargo bike", "folding bike", "city bike", "bike"]
PARTS = ["brake pad set", "charger", "handlebar display", "spare battery", "front box", "chain", "child seat", "back wheel"]
DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "tomorrow", "this week", "next week"]
PLACES = ["cafe", "bakery", "office", "flat", "house", "hotel", "shop", "depot", "warehouse"]
TIMES = ["2 days", "a week", "10 days", "3 weeks", "a month", "since yesterday", "since Monday"]

# Each intent: list of (subject, body) templates. Slots: {order} {model} {part} {day} {place} {time} {serial}
TEMPLATES = {
    "order_status": [
        ("Order status {order}", "Hi, can you tell me the status of my order {order}? I placed it {time} ago."),
        ("Where is my order?", "I ordered a {part} for my {model}, order no {order}. It still hasn't arrived. When will it be delivered?"),
        ("Delivery update", "Please share the tracking details for order {order}. Which courier is it with?"),
        ("{order} not received", "My order {order} shows dispatched but I have not received anything yet. Could you check, please?"),
        ("Expected delivery date?", "Hello team, what is the expected delivery date for the {part} I ordered? Order {order}."),
        ("Re: your order", "Has my order been shipped? It's been {time}. Order number is {order}."),
        ("tracking number", "pls send the tracking number for {order}"),
        ("When will my bike arrive", "We bought a new {model} for our {place}, order {order}. When will it reach us? We need it before {day}."),
        ("Order dispatched?", "Is order {order} dispatched yet? I paid for it {time} ago."),
        ("Status of spare part order", "I need an update on the {part} order {order}. Our {place} is waiting for it."),
        ("Delay in delivery", "Order {order} was supposed to come by {day}. Any update on where it is right now?"),
        ("Order confirmation", "Did you receive my order for a {part}? I didn't get any confirmation. Ref {order}."),
        ("courier details", "Which courier has my parcel? Order {order}. The driver is not answering the phone."),
        ("Is my order on hold?", "My order {order} says on hold. Why? What do I need to do to get it moving?"),
        ("Cancelled order?", "Is my order {order} cancelled? I see a message but I didn't cancel it. Please check the status."),
    ],
    "service_booking": [
        ("Book a service visit", "Hi, I would like to book a service visit for my {model} at our {place}. Is {day} possible?"),
        ("Technician visit needed", "Please send a technician to check our {model}. {day} would work for us."),
        ("Yearly maintenance", "It's been a year since you set up our {model}. We want to schedule the yearly maintenance visit."),
        ("Set-up appointment", "We have bought a {model}. When can your team come to set it up at our {place}?"),
        ("Schedule service", "Can you schedule a service for bike serial {serial}? Morning slots preferred, {day}."),
        ("Need servicing", "Our {model} needs servicing. Please let me know the free slots {day}."),
        ("Book appointment", "I want an appointment with a technician to change the brake pads on my {model}. What dates are free?"),
        ("Visit request", "I'd like to ask for a visit at our {place} for a bike inspection, {day} if possible."),
        ("Preventive maintenance", "We have Comet Care. Please book our yearly check for {serial}."),
        ("Reschedule visit", "The technician visit for our {model} needs to be moved to {day}. Please give new slots."),
        ("service call", "pls arrange a service visit for {model} at our {place}. free {day} after 11am"),
        ("Moving the bikes", "We are moving our {model} to a new {place}. Need a technician to come and set it up there {day}."),
        ("Can someone come?", "Can someone come and have a look at the {model}? I'm free {day}."),
        ("Display update", "Please book a technician to update the display on our {model}, {day} if a slot is free."),
    ],
    "warranty_claim": [
        ("Warranty claim", "My {model} (serial {serial}) has stopped working. It's only {time} old. Is this covered under warranty?"),
        ("Is this under warranty?", "The motor of my {model} burnt out. Serial {serial}. I want to claim warranty."),
        ("Warranty replacement", "The {part} failed within the warranty period. Please replace it free of charge. Serial {serial}."),
        ("warranty?", "my bike {serial} has a dark display. it is still in warranty right? pls confirm"),
        ("Claim for a faulty bike", "We received a faulty {model}. The frame is cracked. We would like a replacement under warranty."),
        ("Warranty status", "Can you check if bike serial {serial} is still under warranty? It was set up around {time} back."),
        ("Free repair?", "Will the repair of my {model} be free? I think it's within 2 years of the day we got it."),
        ("Warranty period", "What is the warranty period on my {model}, serial {serial}, and is it still valid?"),
        ("Motor failure - warranty", "The motor failed on {serial}. We always used your own charger. Please process a warranty claim."),
        ("Extended warranty", "My warranty for {serial} is ending soon. Can I buy the extended warranty, and what does it cover?"),
        ("Covered or not?", "The display on my {model} died. Is a display covered under warranty or do I have to pay?"),
        ("Replacement under guarantee", "Bike {serial} stopped after {time}. Invoice attached. Please replace it under guarantee."),
        ("Claim rejected?", "Why would my warranty claim for {serial} not be covered? The bike is less than 18 months old."),
    ],
    "technical_question": [
        ("Bike making noise", "My {model} is making a rattling noise since {time}. What could be the reason?"),
        ("Short range", "The range of the {model} has dropped. What should I check?"),
        ("Motor keeps cutting out", "The motor of my {model} cuts out after riding for some time. How do I fix this?"),
        ("Charging question", "How do I charge the {model} for the first time? The light on the charger stays red."),
        ("Error code", "Our {model} shows an error code every few minutes. Is something wrong?"),
        ("Specifications", "What is the maximum load and range of the {model}? We need it for deliveries from our {place}."),
        ("Vibration issue", "There is a lot of vibration in the {model} when we ride back to the {place}. Is this normal?"),
        ("Riding in rain", "Is it ok to ride the {model} through a deep puddle? The road was flooded yesterday."),
        ("How often to service", "How often should the chain on the {model} be replaced?"),
        ("Cold weather", "It gets very cold at our {place}, around 0 degrees. Can the {model} battery handle this or should we take it inside?"),
        ("Brakes squeal", "The brakes of the {model} squeal a little when I stop. What does that mean?"),
        ("Bike not starting", "The {model} does not switch on and a red light is on. What should I do?"),
        ("tyre pressure", "how much air should the tyres of the {model} have?"),
        ("Water in the motor", "We ride through a lot of water in winter. Will it damage the {model}?"),
        ("Humming sound", "The {model} hums but the wheel doesn't turn. Is it the motor?"),
    ],
    "complaint": [
        # Calm complaints. The first version only had shouting ones, and missed a customer who was politely leaving.
        ("Missed appointment", "We kept the {place} open for your technician on {day}. Nobody arrived and nobody informed us."),
        ("Visit did not happen", "The visit for our {model} was confirmed for {day}. It did not happen, and our work has stopped because of it."),
        ("Reconsidering", "We have been your customer for many years. After {time} without a working {model}, we are comparing other suppliers."),
        ("Closing our account", "Following the problems with order {order}, we have decided to buy our bikes elsewhere."),
        ("Loss of business", "Our {place} was closed for {time} while we waited for your team. This has cost us a lot."),
        ("Not what we agreed", "Your office said the {part} would be replaced. The technician said something else and left."),
        ("Wrong item again", "The {part} in order {order} is not the one we asked for. It is the second time."),
        ("Honest feedback", "I have to say the service on our {model} was not what we are used to from you."),
        ("Very disappointed", "This is the third time the {model} has failed in {time}. Your service is pathetic. I want a refund."),
        ("Worst service", "Your technician never showed up on {day} even after confirming. Totally unprofessional. I am escalating this."),
        ("Complaint against technician", "The technician who came to our {place} was rude and left without fixing the {model}. Very unhappy."),
        ("Refund demand", "I am fed up. The {model} you sold me is faulty and nobody responds. Refund my money immediately."),
        ("Still not resolved!!", "I have been calling for {time} and no one is helping. This is unacceptable. I will post a review everywhere."),
        ("Overcharged", "Your technician charged me £120 for a visit that should be free under warranty. This is cheating. I want it returned."),
        ("Pathetic experience", "Ordered {order} and got a damaged {part}. Customer care keeps me on hold. Worst company."),
        ("Legal notice", "If my {model} issue is not fixed by {day}, I will go to small claims court."),
        ("Escalation", "I want to speak to the manager. My complaint about {serial} has been ignored for {time}."),
        ("Unhappy with repair", "You repaired the {model} last month and it broke again. Poor quality work. I am not paying again."),
        ("No response", "Nobody has replied to my 4 emails. Is anyone even reading these? Disgusting service."),
        ("Damaged in delivery", "The {model} arrived with a bent frame and your team is refusing to take responsibility. Shameful."),
        ("Very angry customer", "Your company wasted my whole {day}. Our {place} had no bikes all day. Compensate us."),
    ],
    "other": [
        ("Dealership enquiry", "We run a bike shop in Leeds. How can we become a Comet dealer?"),
        ("Job application", "I am a bike mechanic with 3 years experience. Are you hiring technicians?"),
        ("Invoice copy", "Please send a VAT invoice copy for our purchase last month. Company details attached."),
        ("Price list", "Can you share the latest price list for all your bikes?"),
        ("Thank you", "Thanks to your team for the quick help last week. Everything is working fine now."),
        ("Change of address", "Please update our billing address. We have moved our {place} to Salford."),
        ("Supplier registration", "We are a packaging supplier and would like to register as a supplier for Comet Bikes."),
        ("Opening hours", "What are your opening hours on Saturdays? Is the Manchester showroom open?"),
        ("Bulk quote", "We need a quotation for 20 units of {model} for a new apartment building."),
        ("Newsletter unsubscribe", "Please remove me from your marketing emails."),
        ("Partnership", "We are a bike rental company and would like to explore a partnership with you."),
        ("Catalogue request", "Can you email me a brochure or catalogue of your products?"),
        ("Payment confirmation", "We have made the bank transfer for the quotation you sent. Receipt attached for your records."),
        ("Internship", "I am a mechanical engineering student. Do you offer summer internships?"),
    ],
}

GREETINGS = ["Hi,", "Hello,", "Dear Sir or Madam,", "Hi team,", "Hey,", "Good morning,", "", "", "Good afternoon,"]
SIGNOFFS = ["Thanks", "Regards", "Thank you", "Kind regards", "", "Waiting for your reply", "Cheers"]
NAMES = ["Thomas", "Laura", "Lucas", "Emily", "Omar", "Chloe", "Marco", "Hannah", "Peter", "Sarah", "Simon", "Nina"]


def random_order() -> str:
    number = random.randint(30000, 59999)
    return random.choice([f"ORD-{number}", f"#{number}", f"{number}", f"order no. {number}"])


def random_serial() -> str:
    return f"{random.choice(['CX100', 'CX200', 'CX300'])}-{random.randint(10000, 29999)}"


def add_noise(text: str) -> str:
    """Make it look like a real email typed on a phone."""
    if random.random() < 0.15:
        text = text.lower()
    if random.random() < 0.15:
        words = text.split()
        i = random.randrange(len(words))
        if len(words[i]) > 3:
            w = words[i]
            j = random.randrange(len(w) - 1)
            words[i] = w[:j] + w[j + 1] + w[j] + w[j + 2:]  # swap two letters
        text = " ".join(words)
    if random.random() < 0.1:
        text = text.replace("please", "pls").replace("Please", "Pls")
    return text


def make_email(intent: str) -> str:
    subject, body = random.choice(TEMPLATES[intent])
    slots = {"order": random_order(), "model": random.choice(MODELS), "part": random.choice(PARTS),
             "day": random.choice(DAYS), "place": random.choice(PLACES), "time": random.choice(TIMES),
             "serial": random_serial()}
    subject, body = subject.format(**slots), body.format(**slots)
    parts = [random.choice(GREETINGS), add_noise(body), random.choice(SIGNOFFS), random.choice(NAMES)]
    return f"Subject: {subject}\n\n" + "\n".join(p for p in parts if p)


def main() -> None:
    rows = [{"text": make_email(intent), "label": intent} for intent in INTENTS for _ in range(EMAILS_PER_INTENT)]
    random.shuffle(rows)
    n = len(rows)
    splits = {"train": rows[: int(n * 0.8)], "val": rows[int(n * 0.8): int(n * 0.9)], "test": rows[int(n * 0.9):]}
    CLASSIFIER_DATA.mkdir(parents=True, exist_ok=True)
    for name, data in splits.items():
        with open(CLASSIFIER_DATA / f"{name}.jsonl", "w") as f:
            for row in data:
                f.write(json.dumps(row) + "\n")
        print(f"{name}: {len(data)} emails")
    print("\nExample:\n" + rows[0]["text"] + f"\n-> label: {rows[0]['label']}")


if __name__ == "__main__":
    main()

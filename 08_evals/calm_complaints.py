"""20 extra emails: 10 calm complaints and 10 normal emails that look a bit like them.

Written before the calm training templates were added, so they are a fair check of that change.

Run:  python 08_evals/calm_complaints.py
"""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "06_agent")]
import nodes  # noqa: E402

nodes.write_audit = lambda *args, **kwargs: None   # don't touch the audit log


def main() -> None:
    caught = missed = false_alarms = 0
    for email in json.loads((ROOT / "08_evals" / "calm_emails.json").read_text()):
        got = nodes.classify({"email_id": "calm", "email": email})["intent"]
        if email["expected_intent"] == "complaint":
            caught += got == "complaint"
            missed += got != "complaint"
        else:
            false_alarms += got == "complaint"
        print(f"{email['expected_intent']:<19} -> {got:<19} {email['body'][:70]}")
    print(f"\ncalm complaints caught {caught}, missed {missed}. Normal emails sent to a person anyway: {false_alarms}")


if __name__ == "__main__":
    main()

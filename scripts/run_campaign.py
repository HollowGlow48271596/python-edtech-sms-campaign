import argparse
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.edtech_campaign import InfraiClient, Learner, educator_report, send_campaign


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--recipient", required=True, help="Phone number for the demo reminder")
    args = parser.parse_args()

    today = date.today()
    learners = [
        Learner(args.recipient, "Maya", "Algebra 1", today + timedelta(days=3)),
    ]
    deliveries = send_campaign(InfraiClient(), learners, today, "spring-review")
    print({"deliveries": [d.__dict__ for d in deliveries], "report": educator_report(deliveries)})


if __name__ == "__main__":
    main()

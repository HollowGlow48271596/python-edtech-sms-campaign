from datetime import date, timedelta

from src.edtech_campaign import Learner, campaign_messages


def test_campaign_keeps_due_learners_and_skips_expired_deadlines():
    today = date(2026, 10, 24)
    learners = [
        Learner("+1", "Ari", "Geometry", today + timedelta(days=2)),
        Learner("+2", "Bea", "History", today - timedelta(days=1)),
    ]

    messages = campaign_messages(learners, today)

    assert messages == [{"to": "+1", "body": "Hi Ari, Geometry is due in 2 days.", "course": "Geometry"}]

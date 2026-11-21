"""Edtech SMS campaign workflow with a small Infrai HTTP client."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from datetime import date
from typing import Any

import requests


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.status = status
        self.detail = detail


class InfraiClient:
    def __init__(self, key: str | None = None, session: requests.Session | None = None):
        self.key = key or os.environ["INFRAI_API_KEY"]
        self.base_url="https://api.infrai.cc/v1"
        self.session = session or requests.Session()

    def post(self, path: str, payload: dict[str, Any], request_id: str) -> Any:
        for attempt in range(4):
            response = self.session.request(
                "POST",
                f"{self.base_url}{path}",
                headers={
                    "Authorization": f"Bearer {self.key}",
                    "Content-Type": "application/json",
                    "Idempotency-Key": request_id,
                },
                json=payload,
                timeout=20,
            )
            envelope = response.json()
            if response.status_code == 429 and attempt < 3:
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 2**attempt
                time.sleep(delay)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(error.get("code", "REQUEST_REJECTED"), error, response.status_code)
            return envelope.get("data")
        raise RuntimeError("request retry budget exhausted")


@dataclass(frozen=True)
class Learner:
    phone: str
    name: str
    course: str
    deadline: date


@dataclass(frozen=True)
class Delivery:
    phone: str
    status: str
    course: str


def campaign_messages(learners: list[Learner], today: date) -> list[dict[str, str]]:
    """Choose one reminder for each learner whose deadline is still ahead."""
    messages: list[dict[str, str]] = []
    for learner in learners:
        days_left = (learner.deadline - today).days
        if days_left >= 0:
            messages.append(
                {
                    "to": learner.phone,
                    "body": f"Hi {learner.name}, {learner.course} is due in {days_left} days.",
                    "course": learner.course,
                }
            )
    return messages


def send_campaign(
    client: InfraiClient, learners: list[Learner], today: date, campaign_id: str
) -> list[Delivery]:
    messages = campaign_messages(learners, today)
    if not messages:
        return []
    client.post("/sms/batch/send", {"messages": messages}, f"{campaign_id}:sms")
    client.post(
        "/queue/publish_batch",
        {"queue": f"{campaign_id}-pace", "messages": messages},
        f"{campaign_id}:pace",
    )
    return [Delivery(item["to"], "queued", item["course"]) for item in messages]


def educator_report(deliveries: list[Delivery]) -> dict[str, int]:
    report: dict[str, int] = {}
    for delivery in deliveries:
        report[delivery.status] = report.get(delivery.status, 0) + 1
    return report

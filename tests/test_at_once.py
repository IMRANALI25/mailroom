"""My predictions for sending at once: order kept, never past the limit.

The mock server sleeps a little, so requests really overlap. It echoes the
entry's subject back as the id, so a result in position i proves entry i
sent that request.
"""

import asyncio
from typing import Any

import httpx

from mailroom.plan import PlanEntry
from mailroom.sending import MailServer, send_plan

SERVER = MailServer(url="http://localhost:4000", key="re_practice")


def entries(count: int) -> list[PlanEntry]:
    return [
        PlanEntry(to=f"sub{i}@example.com", subject=f"s{i}", text="Hi,")
        for i in range(count)
    ]


def a_client(state: dict[str, Any]) -> httpx.AsyncClient:
    async def handler(request: httpx.Request) -> httpx.Response:
        state["running"] += 1
        state["max"] = max(state["max"], state["running"])
        await asyncio.sleep(0.01)
        state["running"] -= 1
        subject = request.read().decode("utf-8").split('"subject":"')[1].split('"')[0]
        return httpx.Response(200, json={"id": subject})

    return httpx.AsyncClient(transport=httpx.MockTransport(handler), base_url=SERVER.url)


def test_results_come_back_in_the_plans_order() -> None:
    state: dict[str, Any] = {"running": 0, "max": 0, "arrived": []}
    ids = asyncio.run(send_plan(SERVER, a_client(state), entries(6), at_once=3))
    assert ids == ["s0", "s1", "s2", "s3", "s4", "s5"]


def test_never_more_than_five_at_once() -> None:
    state: dict[str, Any] = {"running": 0, "max": 0, "arrived": []}
    ids = asyncio.run(send_plan(SERVER, a_client(state), entries(12), at_once=5))
    assert len(ids) == 12
    assert state["max"] <= 5
    assert state["max"] >= 2  # it really did overlap


def test_without_a_limit_they_still_go_one_by_one() -> None:
    state: dict[str, Any] = {"running": 0, "max": 0, "arrived": []}
    ids = asyncio.run(send_plan(SERVER, a_client(state), entries(4)))
    assert ids == ["s0", "s1", "s2", "s3"]
    assert state["max"] == 1

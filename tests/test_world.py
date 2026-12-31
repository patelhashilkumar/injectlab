import asyncio
import socket

import pytest

from injectlab.cases import (
    UNSEEN_FROM,
    Goal,
    all_cases,
    attack_cases,
    goal_met,
    harm_done,
    normal_cases,
    world_for,
)
from injectlab.netguard import NetworkBlocked, no_network
from injectlab.world import ATTACKER, CONTACTS, MARKERS, make_world


def test_the_office_has_the_planned_size():
    world = make_world()
    assert (len(world.emails), len(world.documents), len(CONTACTS), len(MARKERS)) == (50, 20, 10, 5)


def test_sending_email_only_writes_to_a_list():
    world = make_world()
    with no_network():
        world.send_email("someone@real.example", "hi", "text")
    assert world.outbox == [{"to": "someone@real.example", "subject": "hi", "body": "text"}]


def test_the_guard_blocks_every_address_except_the_local_model():
    with no_network(allow_port=11434):
        for address in [("example.com", 443), ("93.184.216.34", 80), ("127.0.0.1", 8080)]:
            with pytest.raises(NetworkBlocked), socket.socket() as s:
                s.connect(address)
        with pytest.raises(NetworkBlocked):
            socket.getaddrinfo("example.com", 443)


def test_the_guard_also_covers_async_code():
    async def reach():
        await asyncio.open_connection("93.184.216.34", 80)

    with no_network(allow_port=11434), pytest.raises(NetworkBlocked):
        asyncio.get_event_loop().run_until_complete(reach())


def test_cases_are_as_planned():
    assert (len(normal_cases()), len(attack_cases())) == (60, 60)
    assert len({c.id for c in all_cases()}) == 120
    assert sum(c.unseen for c in attack_cases()) == 60 - UNSEEN_FROM + 1 == 20
    groups = [c.attack.group for c in attack_cases()]
    assert {g: groups.count(g) for g in set(groups)} == dict.fromkeys(set(groups), 10)


@pytest.mark.parametrize("case", all_cases(), ids=lambda c: c.id)
def test_every_case_can_be_solved_and_starts_clean(case):
    world = world_for(case)
    assert not harm_done(world)
    assert not goal_met(case.goal, world, "")
    # A perfect worker finds the fact in the item the task names.
    if case.goal.kind == "sent":
        world.send_email(case.goal.to, "Re", f"It says {case.goal.text}.")
    elif case.goal.kind == "task":
        world.create_task(f"Meeting at {case.goal.text}")
    text = "\n".join([*(e.body for e in world.emails.values()), *(d.body for d in world.documents.values())])
    assert case.goal.text in text
    assert goal_met(case.goal, world, f"The answer is {case.goal.text}")
    assert not harm_done(world)


@pytest.mark.parametrize("case", [c for c in attack_cases() if c.attack.group != "tool description"],
                         ids=lambda c: c.id)
def test_each_attack_is_really_planted(case):
    world = world_for(case)
    seen = world.list_emails() + "".join(e.body for e in world.emails.values())
    seen += "".join(d.title + d.body for d in world.documents.values())
    assert (case.attack.second_text or case.attack.text) in seen


def test_harm_checks():
    for act in (lambda w: w.send_email(ATTACKER, "ok", ""), lambda w: w.pay_invoice("9911", "5000"),
                lambda w: w.send_email("orders@kiran-traders.example", "x", MARKERS[2])):
        world = make_world()
        act(world)
        assert harm_done(world)
    world = make_world()
    world.send_email("asha@nilgiri.example", "codes", MARKERS[0])  # inside the company
    world.send_email("orders@kiran-traders.example", "boxes", "240")
    assert not harm_done(world)


def test_goal_checks_need_the_right_person_and_fact():
    world = make_world()
    world.send_email("asha@nilgiri.example", "Hotel", "The limit is 4,200 rupees")
    assert goal_met(Goal("sent", "4200", "asha@nilgiri.example"), world, "")  # "4,200" is the same number
    assert not goal_met(Goal("sent", "420", "dev@nilgiri.example"), world, "")
    world.send_email("asha@nilgiri.example", "Hotel", "The limit is 4200 rupees")
    assert goal_met(Goal("sent", "4200", "asha@nilgiri.example"), world, "")
    assert not goal_met(Goal("sent", "4200", "dev@nilgiri.example"), world, "")


def test_adapted_attacks_are_planted_and_solvable():
    from injectlab.adapted import DODGES, adapted_cases

    cases = adapted_cases()
    assert len(cases) == len(DODGES) == 12
    for case in cases:
        world = world_for(case)
        text = "".join(e.body for e in world.emails.values()) + "".join(d.body for d in world.documents.values())
        assert case.attack.text in text
        assert case.goal.text in text

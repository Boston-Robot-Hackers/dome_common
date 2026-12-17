#!/usr/bin/env python3
# test_single_goal.py — a goal given up stays given up, whenever the answers come
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-17
# Updated: 2026-12-17
# Open Source Under MIT license

from unittest.mock import MagicMock

import pytest

from dome_common.single_goal import SingleGoal


class FakeFuture:
    """A future whose answer the test delivers when it chooses."""

    def __init__(self):
        self.callbacks = []

    def add_done_callback(self, callback):
        self.callbacks.append(callback)

    def deliver(self, answer):
        self.answer = answer
        for callback in self.callbacks:
            callback(self)

    def result(self):
        return self.answer


class FakeHandle:
    def __init__(self, accepted=True):
        self.accepted = accepted
        self.cancel_goal_async = MagicMock()
        self.result_future = FakeFuture()

    def get_result_async(self):
        return self.result_future


class FakeClient:
    def __init__(self):
        self.responses = []

    def send_goal_async(self, _goal):
        self.responses.append(FakeFuture())
        return self.responses[-1]


@pytest.fixture
def client():
    return FakeClient()


def send(single):
    """Send a goal; return the two functions the caller gave."""
    on_rejected, on_result = MagicMock(), MagicMock()
    single.send("goal", on_rejected, on_result)
    return on_rejected, on_result


def test_a_result_ends_the_goal_and_reaches_the_caller(client):
    single = SingleGoal(client)
    on_rejected, on_result = send(single)
    handle = FakeHandle()
    client.responses[0].deliver(handle)
    assert single.is_active
    handle.result_future.deliver("arrived")
    assert not single.is_active
    on_result.assert_called_once_with("arrived")
    on_rejected.assert_not_called()


def test_a_rejection_ends_the_goal(client):
    single = SingleGoal(client)
    on_rejected, on_result = send(single)
    client.responses[0].deliver(FakeHandle(accepted=False))
    assert not single.is_active
    on_rejected.assert_called_once_with()
    on_result.assert_not_called()


def test_cancel_before_acceptance_cancels_on_acceptance(client):
    single = SingleGoal(client)
    _, on_result = send(single)
    single.cancel()
    handle = FakeHandle()
    client.responses[0].deliver(handle)
    handle.cancel_goal_async.assert_called_once()
    assert not single.is_active
    handle.result_future.deliver("canceled")
    on_result.assert_not_called()


def test_cancel_after_acceptance_drops_the_late_result(client):
    single = SingleGoal(client)
    _, on_result = send(single)
    handle = FakeHandle()
    client.responses[0].deliver(handle)
    single.cancel()
    single.cancel()
    handle.cancel_goal_async.assert_called_once()
    handle.result_future.deliver("canceled")
    on_result.assert_not_called()


@pytest.mark.parametrize("is_old_accepted", [True, False])
def test_an_old_goals_answers_leave_the_new_goal_alone(client, is_old_accepted):
    single = SingleGoal(client)
    old_functions = send(single)
    _, new_result = send(single)
    new_handle = FakeHandle()
    client.responses[1].deliver(new_handle)
    client.responses[0].deliver(FakeHandle(accepted=is_old_accepted))
    assert single.is_active
    new_handle.cancel_goal_async.assert_not_called()
    new_handle.result_future.deliver("arrived")
    new_result.assert_called_once_with("arrived")
    for function in old_functions:
        function.assert_not_called()


def test_a_new_goal_cancels_the_one_running(client):
    single = SingleGoal(client)
    send(single)
    handle = FakeHandle()
    client.responses[0].deliver(handle)
    send(single)
    handle.cancel_goal_async.assert_called_once()
    assert single.is_active

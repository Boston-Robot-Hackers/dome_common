#!/usr/bin/env python3
# single_goal — send one action goal at a time, and never lose a cancel
# Author: Pito Salas and Claude Code
# Version: 1
# Created: 2026-12-17
# Updated: 2026-12-17
# Open Source Under MIT license
"""An action goal is sent, accepted and finished in three separate messages, and the
sender may give it up between any two of them. `SingleGoal` numbers its goals and looks
at the number each time an answer arrives:

- A goal given up before it was accepted is cancelled when the acceptance comes.
- Only the newest goal's rejection or result reaches the caller, and only once.

It works with any rclpy `ActionClient` but imports no ROS. The caller's functions run on
whichever thread the answer came in on, with no lock held.
"""

import functools
import threading
from collections.abc import Callable


class SingleGoal:
    """At most one wanted goal on one action client."""

    def __init__(self, client):
        self.client = client
        self.lock = threading.Lock()
        self.last_number = 0
        self.wanted: int | None = None  # the number of the goal still wanted
        self.handle = None  # its handle, once the server has accepted it

    @property
    def is_active(self) -> bool:
        return self.wanted is not None

    def send(
        self, goal, on_rejected: Callable[[], None], on_result: Callable[[object], None]
    ) -> None:
        """Send `goal`, giving up any earlier one.

        Exactly one of the two functions is called, unless the goal is given up first.
        `on_result` gets the action's result response (`.status`, `.result`).
        """
        self.cancel()
        with self.lock:
            self.last_number += 1
            number = self.wanted = self.last_number
        self.client.send_goal_async(goal).add_done_callback(
            functools.partial(self.on_response, number, on_rejected, on_result)
        )

    def cancel(self) -> None:
        """Give up the wanted goal, if any; nothing more is heard of it."""
        with self.lock:
            handle, self.handle, self.wanted = self.handle, None, None
        if handle is not None:
            handle.cancel_goal_async()

    def on_response(self, number: int, on_rejected, on_result, future) -> None:
        handle = future.result()
        if not handle.accepted:
            if self.finish(number):
                on_rejected()
            return
        with self.lock:
            is_wanted = self.wanted == number
            if is_wanted:
                self.handle = handle
        if not is_wanted:
            handle.cancel_goal_async()
            return
        handle.get_result_async().add_done_callback(
            functools.partial(self.on_done, number, on_result)
        )

    def on_done(self, number: int, on_result, future) -> None:
        if self.finish(number):
            on_result(future.result())

    def finish(self, number: int) -> bool:
        """End goal `number`; False when it was no longer the wanted one."""
        with self.lock:
            if self.wanted != number:
                return False
            self.handle, self.wanted = None, None
            return True

## Student Name: Brandon Ngo
## Student ID: 218777714

"""
Task B: Event Registration with Waitlist (Stub)
In this lab, you will design and implement an Event Registration with Waitlist system using an LLM assistant as your primary programming collaborator. 
You are asked to implement a Python module that manages registration for a single event with a fixed capacity. 
The system must:
•	Accept a fixed capacity.
•	Register users until capacity is reached.
•	Place additional users into a FIFO waitlist.
•	Automatically promote the earliest waitlisted user when a registered user cancels.
•	Prevent duplicate registrations.
•	Allow users to query their current status.

The system must ensure that:
•	The number of registered users never exceeds capacity.
•	Waitlist ordering preserves FIFO behavior.
•	Promotions occur deterministically under identical operation sequences.

The module must preserve the following invariants:
•	A user may not appear more than once in the system.
•	A user may not simultaneously exist in multiple states.
•	The system state must remain consistent after every operation.

The system must correctly handle non-trivial scenarios such as:
•	Multiple cancellations in sequence.
•	Users attempting to re-register after canceling.
•	Waitlisted users canceling before promotion.
•	Capacity equal to zero.
•	Simultaneous or rapid consecutive operations.
•	Queries during state transitions.

The output consists of the updated registration state and ordered lists of registered and waitlisted users after each operation.
"""

from dataclasses import dataclass
from typing import List, Optional


class DuplicateRequest(Exception):
    """Raised if a user tries to register but is already registered or waitlisted."""
    pass


class NotFound(Exception):
    """Raised if a user cannot be found for cancellation (if required by handout)."""
    pass


@dataclass(frozen=True)
class UserStatus:
    """
    state:
      - "registered"
      - "waitlisted"
      - "none"
    position: 1-based waitlist position if waitlisted; otherwise None
    """
    state: str
    position: Optional[int] = None


@dataclass(frozen=True)
class CancelResult:
    """
    Result of a cancel operation providing transparency into what happened.
    cancelled_user: the user who was removed
    promoted_user: the user promoted from waitlist to registered (if any)
    reason: human-readable explanation of the action taken
    """
    cancelled_user: str
    promoted_user: Optional[str] = None
    reason: str = ""


class EventRegistration:
    """
    Students must implement this class per the lab handout.
    Deterministic ordering is required (e.g., FIFO waitlist, predictable registration order).
    """

    def __init__(self, capacity: int) -> None:
        """
        Args:
            capacity: maximum number of registered users (>= 0)
        """
        if capacity < 0:
            raise ValueError("Capacity must be non-negative")
        self._capacity = capacity
        self._registered: List[str] = []
        self._waitlist: List[str] = []
        self._event_log: List[dict] = []

    def register(self, user_id: str) -> UserStatus:
        """
        Register a user:
          - if capacity available -> registered
          - else -> waitlisted (FIFO)

        Raises:
            DuplicateRequest if user already exists (registered or waitlisted)
        """
        if not user_id or not user_id.strip():
            raise ValueError("User ID must not be empty or whitespace-only")

        if user_id in self._registered or user_id in self._waitlist:
            self._log("register", user_id, "rejected",
                      f"User '{user_id}' is already in the system")
            raise DuplicateRequest(f"User '{user_id}' is already in the system")

        if len(self._registered) < self._capacity:
            self._registered.append(user_id)
            self._log("register", user_id, "registered",
                      f"User '{user_id}' registered successfully "
                      f"({len(self._registered)}/{self._capacity} slots filled)")
            return UserStatus("registered")

        self._waitlist.append(user_id)
        position = len(self._waitlist)
        self._log("register", user_id, "waitlisted",
                  f"Event at capacity ({self._capacity}/{self._capacity}). "
                  f"User '{user_id}' added to waitlist at position {position}")
        return UserStatus("waitlisted", position)

    def cancel(self, user_id: str) -> CancelResult:
        """
        Cancel a user:
          - if registered -> remove and promote earliest waitlisted user (if any)
          - if waitlisted -> remove from waitlist

        Returns:
            CancelResult with details about the cancellation and any promotion

        Raises:
            NotFound if user is not registered or waitlisted
        """
        if user_id in self._registered:
            self._registered.remove(user_id)
            promoted = None
            if self._waitlist:
                promoted = self._waitlist.pop(0)
                self._registered.append(promoted)
                reason = (f"User '{user_id}' removed from registered. "
                          f"User '{promoted}' promoted from waitlist to registered")
            else:
                reason = (f"User '{user_id}' removed from registered. "
                          f"No waitlisted users to promote")
            self._log("cancel", user_id, "cancelled", reason)
            return CancelResult(cancelled_user=user_id,
                                promoted_user=promoted, reason=reason)

        if user_id in self._waitlist:
            self._waitlist.remove(user_id)
            reason = f"User '{user_id}' removed from waitlist"
            self._log("cancel", user_id, "cancelled", reason)
            return CancelResult(cancelled_user=user_id, reason=reason)

        self._log("cancel", user_id, "rejected",
                  f"User '{user_id}' not found in the system")
        raise NotFound(f"User '{user_id}' not found in the system")

    def status(self, user_id: str) -> UserStatus:
        """
        Return status of a user:
          - registered
          - waitlisted with position (1-based)
          - none
        """
        if user_id in self._registered:
            return UserStatus("registered")

        if user_id in self._waitlist:
            position = self._waitlist.index(user_id) + 1
            return UserStatus("waitlisted", position)

        return UserStatus("none")

    def snapshot(self) -> dict:
        """
        Return a deterministic snapshot of internal state.
        """
        return {
            "registered": list(self._registered),
            "waitlist": list(self._waitlist),
        }

    def get_event_log(self) -> List[dict]:
        """
        Return a copy of the operation log for auditing and transparency.
        Each entry contains: operation, user_id, result, and reason.
        """
        return list(self._event_log)

    def _log(self, operation: str, user_id: str, result: str,
             reason: str) -> None:
        self._event_log.append({
            "operation": operation,
            "user_id": user_id,
            "result": result,
            "reason": reason,
        })

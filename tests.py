import pytest

from solution import EventRegistration, UserStatus, DuplicateRequest, NotFound


def test_register_until_capacity_then_waitlist_fifo_positions():
    er = EventRegistration(capacity=2)

    s1 = er.register("u1")
    s2 = er.register("u2")
    s3 = er.register("u3")
    s4 = er.register("u4")

    assert s1 == UserStatus("registered")
    assert s2 == UserStatus("registered")
    assert s3 == UserStatus("waitlisted", 1)
    assert s4 == UserStatus("waitlisted", 2)

    snap = er.snapshot()
    assert snap["registered"] == ["u1", "u2"]
    assert snap["waitlist"] == ["u3", "u4"]


def test_cancel_registered_promotes_earliest_waitlisted_fifo():
    er = EventRegistration(capacity=1)
    er.register("u1")
    er.register("u2")  # waitlist
    er.register("u3")  # waitlist

    er.cancel("u1")  # should promote u2

    assert er.status("u1") == UserStatus("none")
    assert er.status("u2") == UserStatus("registered")
    assert er.status("u3") == UserStatus("waitlisted", 1)

    snap = er.snapshot()
    assert snap["registered"] == ["u2"]
    assert snap["waitlist"] == ["u3"]


def test_duplicate_register_raises_for_registered_and_waitlisted():
    er = EventRegistration(capacity=1)
    er.register("u1")
    with pytest.raises(DuplicateRequest):
        er.register("u1")

    er.register("u2")  # waitlisted
    with pytest.raises(DuplicateRequest):
        er.register("u2")


def test_waitlisted_cancel_removes_and_updates_positions():
    er = EventRegistration(capacity=1)
    er.register("u1")
    er.register("u2")  # waitlist pos1
    er.register("u3")  # waitlist pos2

    er.cancel("u2")    # remove from waitlist

    assert er.status("u2") == UserStatus("none")
    assert er.status("u3") == UserStatus("waitlisted", 1)

    snap = er.snapshot()
    assert snap["registered"] == ["u1"]
    assert snap["waitlist"] == ["u3"]


def test_capacity_zero_all_waitlisted_and_promotion_never_happens():
    er = EventRegistration(capacity=0)
    assert er.register("u1") == UserStatus("waitlisted", 1)
    assert er.register("u2") == UserStatus("waitlisted", 2)

    # No one can ever be registered when capacity=0
    assert er.status("u1") == UserStatus("waitlisted", 1)
    assert er.status("u2") == UserStatus("waitlisted", 2)
    assert er.snapshot()["registered"] == []

    # Cancel unknown should raise NotFound
    with pytest.raises(NotFound):
        er.cancel("missing")



#################################################################################
# Add your own additional tests here to cover more cases and edge cases as needed.
#################################################################################


def test_double_cancellation_raises_not_found():
    """EC3: A user who already cancelled cannot be cancelled again. (C2)"""
    er = EventRegistration(capacity=2)
    er.register("u1")
    er.cancel("u1")

    with pytest.raises(NotFound):
        er.cancel("u1")


def test_re_registration_after_cancellation():
    """EC4 / AC5: A cancelled user can re-register as a new user. (C1, C2, C3)"""
    er = EventRegistration(capacity=1)
    er.register("u1")
    er.register("u2")  # waitlisted

    er.cancel("u1")  # u2 promoted
    assert er.status("u1") == UserStatus("none")
    assert er.status("u2") == UserStatus("registered")

    s = er.register("u1")  # re-registers, capacity full -> waitlisted
    assert s == UserStatus("waitlisted", 1)
    assert er.snapshot()["waitlist"] == ["u1"]


def test_cancel_registered_with_empty_waitlist():
    """EC6: Cancelling a registered user with no waitlist simply removes them. (C1)"""
    er = EventRegistration(capacity=2)
    er.register("u1")
    er.register("u2")

    er.cancel("u1")

    assert er.status("u1") == UserStatus("none")
    snap = er.snapshot()
    assert snap["registered"] == ["u2"]
    assert snap["waitlist"] == []


def test_multiple_sequential_cancellations_with_promotions():
    """Multiple cancellations each trigger independent promotions. (C1, C3)"""
    er = EventRegistration(capacity=1)
    er.register("u1")
    er.register("u2")  # waitlist pos 1
    er.register("u3")  # waitlist pos 2
    er.register("u4")  # waitlist pos 3

    er.cancel("u1")  # promotes u2
    assert er.status("u2") == UserStatus("registered")
    assert er.status("u3") == UserStatus("waitlisted", 1)

    er.cancel("u2")  # promotes u3
    assert er.status("u3") == UserStatus("registered")
    assert er.status("u4") == UserStatus("waitlisted", 1)

    er.cancel("u3")  # promotes u4
    assert er.status("u4") == UserStatus("registered")
    assert er.snapshot() == {"registered": ["u4"], "waitlist": []}


def test_status_unknown_user_returns_none():
    """Querying a user not in the system returns 'none' without raising. (C2)"""
    er = EventRegistration(capacity=5)
    assert er.status("ghost") == UserStatus("none")


def test_cancel_waitlisted_in_zero_capacity_no_promotion():
    """EC1: In zero-capacity, cancelling a waitlisted user does not promote anyone. (C1, C5)"""
    er = EventRegistration(capacity=0)
    er.register("u1")
    er.register("u2")

    er.cancel("u1")

    assert er.status("u1") == UserStatus("none")
    assert er.status("u2") == UserStatus("waitlisted", 1)
    assert er.snapshot()["registered"] == []


def test_negative_capacity_raises_value_error():
    """C5: Negative capacity is invalid and must be rejected."""
    with pytest.raises(ValueError):
        EventRegistration(capacity=-1)


def test_whitespace_user_id_raises():
    """AC7 / C6: Whitespace-only user IDs are invalid and must be rejected."""
    er = EventRegistration(capacity=5)
    with pytest.raises(ValueError):
        er.register("")
    with pytest.raises(ValueError):
        er.register("   ")


def test_all_users_cancel_system_empty():
    """EC9: After all users cancel, the system is completely empty. (C1, C2)"""
    er = EventRegistration(capacity=2)
    er.register("u1")
    er.register("u2")
    er.register("u3")  # waitlisted

    er.cancel("u1")  # promotes u3
    er.cancel("u2")
    er.cancel("u3")

    assert er.snapshot() == {"registered": [], "waitlist": []}
    assert er.status("u1") == UserStatus("none")
    assert er.status("u2") == UserStatus("none")
    assert er.status("u3") == UserStatus("none")

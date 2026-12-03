from __future__ import annotations

import threading
import time

from src.inference_admission import InferenceAdmission


def test_fifo_admits_one_waiter_at_a_time_and_bounds_queue():
    gate = InferenceAdmission(max_waiting=2)
    entered = []
    assert gate.acquire(timeout=0.1)
    first_inside, release_first = threading.Event(), threading.Event()

    def request(label):
        if gate.acquire(timeout=1.0):
            try:
                entered.append(label)
                if label == "first":
                    first_inside.set()
                    release_first.wait(0.8)
            finally:
                gate.release()

    def wait_for_length(n):
        deadline = time.monotonic() + 0.5
        while time.monotonic() < deadline and gate.waiting_count != n:
            time.sleep(0.001)
        assert gate.waiting_count == n

    first = threading.Thread(target=request, args=("first",))
    second = threading.Thread(target=request, args=("second",))
    first.start()
    wait_for_length(1)
    second.start()
    try:
        wait_for_length(2)
        assert not gate.acquire(timeout=0.1)
    finally:
        gate.release()
    try:
        assert first_inside.wait(0.6)
        assert entered == ["first"]
    finally:
        release_first.set()
        first.join(2)
        second.join(2)
    assert not first.is_alive() and not second.is_alive()
    assert entered == ["first", "second"]


def test_timed_out_ticket_does_not_block_future_camera():
    gate = InferenceAdmission(max_waiting=1)
    assert gate.acquire(timeout=0.1)
    try:
        assert not gate.acquire(timeout=0.01)
        assert gate.waiting_count == 0
    finally:
        gate.release()
    assert gate.acquire(timeout=0.1)
    gate.release()


def test_cancelled_waiter_leaves_queue_without_blocking_next_camera():
    gate = InferenceAdmission(max_waiting=2)
    assert gate.acquire(timeout=0.1)
    cancel = threading.Event()
    entered = []
    started = threading.Event()

    def cancelled_waiter():
        started.set()
        if gate.acquire(timeout=2.0, cancel_event=cancel):
            try:
                entered.append("cancelled")
            finally:
                gate.release()

    t = threading.Thread(target=cancelled_waiter)
    t.start()
    assert started.wait(0.5)
    deadline = time.monotonic() + 0.5
    while time.monotonic() < deadline and gate.waiting_count != 1:
        time.sleep(0.001)
    cancel.set()
    t.join(1.0)
    gate.release()
    assert not t.is_alive()
    assert gate.waiting_count == 0
    assert entered == []
    assert gate.acquire(timeout=0.1)
    gate.release()


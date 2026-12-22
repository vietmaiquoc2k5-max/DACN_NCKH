from concurrent.futures import ThreadPoolExecutor
import sqlite3

import pytest

from src.two_level_store import TwoLevelStore


def test_independent_deadlines_and_reception(tmp_path):
    now = [100.0]
    store = TwoLevelStore(tmp_path / 'alerts.db', lambda: now[0])
    assert store.create(1)
    now[0] = 103
    assert not store.create(1)
    assert store.create(2)
    assert store.decide(1, 'RECEIVED', 'operator') == 'PENDING'
    assert store.decide(2, 'FALSE_ALARM', 'operator', 'reflection') == 'FALSE_ALARM'
    now[0] = 110
    assert store.escalate_due() == [1]
    assert store.get(1)['deadline'] == 110
    assert store.get(1)['escalation_source'] == 'AUTO'
    assert store.get(2)['state'] == 'FALSE_ALARM'


def test_deadline_enforced_even_before_worker_runs_and_restart(tmp_path):
    now = [10.0]
    path = tmp_path / 'alerts.db'
    TwoLevelStore(path, lambda: now[0]).create(8)
    now[0] = 20
    store = TwoLevelStore(path, lambda: now[0])
    assert store.decide(8, 'FALSE_ALARM', 'operator', 'test') == 'ESCALATED'
    assert store.get(8)['escalation_source'] == 'AUTO'
    assert store.escalate_due() == []


def test_simultaneous_operator_decisions_have_one_terminal_transition(tmp_path):
    path = tmp_path / 'alerts.db'
    store = TwoLevelStore(path, lambda: 100)
    store.create(1)
    def decide(action):
        return store.decide(1, action, 'operator', 'reason')
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(decide, ['CONFIRM', 'FALSE_ALARM']))
    with sqlite3.connect(path) as db:
        actions = [r[0] for r in db.execute('SELECT action FROM two_level_audit WHERE incident_id=1')]
    assert sum(a in ('ESCALATED_HUMAN', 'FALSE_ALARM') for a in actions) == 1


def test_reason_and_human_confirmation(tmp_path):
    store = TwoLevelStore(tmp_path / 'alerts.db', lambda: 100)
    store.create(1)
    with pytest.raises(ValueError):
        store.decide(1, 'FALSE_ALARM', 'operator', ' ')
    assert store.decide(1, 'CONFIRM', 'operator') == 'ESCALATED'
    assert store.get(1)['escalation_source'] == 'HUMAN'

"""Regression for the current separation of Studio supplements and official statements."""
import pytest

import test_gt_studio_positive_remediation as fixtures
from ground_truth_studio.v6_review_staging import submitted_statement


@pytest.fixture
def studio():
    case = fixtures.TestPositiveRemediation()
    try:
        case.setUp()
        yield case
    finally:
        case.doCleanups()


def test_retained_supplement_does_not_become_an_exportable_review(studio):
    historical_fire, smoke_a, smoke_b = studio.pos08()
    protected = studio.protected_state()
    original = [
        submitted_statement(studio.repository, token, row["id"])
        for token, row in ((studio.a, smoke_a), (studio.b, smoke_b), (studio.b, historical_fire))
    ]
    event_id = "VAL_POS_08_FIRE"
    task = studio.service.assign(studio.judge, event_id, "synthetic protocol boundary")

    with pytest.raises(ValueError, match="độc lập"):
        studio.service.submit(
            studio.b, task, "FIRE", 2, 8, "synthetic", full_view=True, independent=False,
        )
    studio.service.submit(
        studio.b, task, "FIRE", 2, 8, "synthetic", full_view=True, independent=True,
    )
    with pytest.raises(PermissionError):
        studio.service.review_supplement(studio.b, task, "RETAIN_REFERENCE", "synthetic")
    studio.service.review_supplement(studio.judge, task, "RETAIN_REFERENCE", "synthetic")

    records = [
        row for row in studio.service.inspect(studio.judge, event_id)["workflow_records"]
        if row.get("task_id") == task and row["action"] in {
            "POSITIVE_SUPPLEMENT_SUBMITTED", "POSITIVE_SUPPLEMENT_REVIEWED",
        }
    ]
    assert len(records) == 2
    assert all(row["official"] is False for row in records)
    for identifier in (task, *(str(row["audit_id"]) for row in records)):
        with pytest.raises(PermissionError, match="Only your own review"):
            submitted_statement(studio.repository, studio.b, identifier)

    assert studio.protected_state() == protected
    assert [
        submitted_statement(studio.repository, token, row["id"])
        for token, row in ((studio.a, smoke_a), (studio.b, smoke_b), (studio.b, historical_fire))
    ] == original

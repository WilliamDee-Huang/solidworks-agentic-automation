import pytest

from sw_agent_loop import Stage, WorkflowJournal


def test_happy_path_round_trip(tmp_path):
    journal = WorkflowJournal("run-1", {"part": "plate"})
    journal.transition(Stage.PLANNED, "contract ready")
    journal.transition(Stage.EXECUTING, "modeling")
    journal.transition(Stage.REVIEWING, "artifacts written")
    journal.transition(Stage.ACCEPTED, "checks passed")
    path = journal.save(tmp_path / "workflow.json")

    loaded = WorkflowJournal.load(path)
    assert loaded.stage is Stage.ACCEPTED
    assert len(loaded.history) == 4


def test_cannot_skip_review():
    journal = WorkflowJournal("run-2", {})
    journal.transition(Stage.PLANNED, "contract ready")
    journal.transition(Stage.EXECUTING, "modeling")
    with pytest.raises(ValueError, match="invalid workflow transition"):
        journal.transition(Stage.ACCEPTED, "saved")

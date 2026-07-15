import json

import pytest

from sw_evidence import EvidenceRecorder, atomic_write_json


def test_atomic_write_json_handles_non_ascii(tmp_path):
    path = atomic_write_json(tmp_path / "evidence.json", {"message": "装配完成"})
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["message"] == "装配完成"


def test_recorder_tracks_missing_required_artifact(tmp_path):
    output = tmp_path / "run.json"
    recorder = EvidenceRecorder("run-1", output, request={"kind": "part"})
    recorder.event("model", "pass", "feature created", body_count=1)
    recorder.artifact("step", tmp_path / "missing.step", required=False)
    recorder.check("body-count", True, expected=1, actual=1)
    recorder.finalize("accepted")

    payload = json.loads(output.read_text(encoding="utf-8"))
    assert payload["status"] == "accepted"
    assert payload["artifacts"][0]["exists"] is False
    assert payload["events"][0]["data"]["body_count"] == 1


def test_recorder_refuses_acceptance_when_required_check_fails(tmp_path):
    recorder = EvidenceRecorder("run-2", tmp_path / "run.json")
    recorder.check("real-mates", False, expected=2, actual=0)
    with pytest.raises(ValueError, match="cannot accept run"):
        recorder.finalize("accepted")


def test_recorder_refuses_acceptance_when_required_artifact_is_missing(tmp_path):
    recorder = EvidenceRecorder("run-3", tmp_path / "run.json")
    recorder.artifact("native-cad", tmp_path / "missing.sldprt")
    with pytest.raises(ValueError, match="cannot accept run"):
        recorder.finalize("accepted")

"""End-to-end generic example: build, export, review, and record evidence."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from sw_agent_loop import Stage, WorkflowJournal
from sw_connect import mm, rebuild_document
from sw_evidence import EvidenceRecorder
from sw_part import extrude_boss, sketch, sketch_circle, sketch_rectangle
from sw_resource_guard import assert_can_start
from sw_review import run_review
from sw_session import SolidWorksSession


def build(output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    request = {
        "part": "generic mounting plate",
        "dimensions_mm": {"width": 100, "height": 70, "thickness": 8},
        "holes_mm": {"diameter": 8, "center_offsets": [40, 25]},
    }
    journal = WorkflowJournal("mounting-plate-demo", request)
    evidence = EvidenceRecorder(
        journal.run_id,
        output_dir / "evidence.json",
        request=request,
    )

    decision = assert_can_start("solidworks", allow_reuse=True)
    evidence.event("preflight", "pass", decision.reason, reuse=decision.reuse_existing)
    journal.transition(Stage.PLANNED, "Inputs and acceptance checks recorded")
    journal.transition(Stage.EXECUTING, "Creating the mounting plate")

    session = None
    model = None
    try:
        session = SolidWorksSession()
        model = session.new_part()
        with sketch(model, "Front Plane") as sketch_name:
            sketch_rectangle(model, 0, 0, mm(100), mm(70))
            for x in (-40, 40):
                for y in (-25, 25):
                    sketch_circle(model, mm(x), mm(y), mm(4))

        feature = extrude_boss(model, sketch_name, mm(8))
        if feature is None:
            raise RuntimeError("mounting plate extrusion returned None")

        edit_ok, force_ok = rebuild_document(model)
        evidence.check("rebuild", edit_ok and force_ok, expected=True, actual=[edit_ok, force_ok])
        native_path = output_dir / "mounting_plate.sldprt"
        step_path = output_dir / "mounting_plate.step"
        session.save(model, str(native_path))
        session.export(model, str(step_path))
        journal.transition(Stage.REVIEWING, "Native CAD and STEP were written")

        report, report_path = run_review(
            model,
            output_dir / "review",
            basename="mounting_plate",
            expected_outputs=[native_path, step_path],
        )
        evidence.artifact("native-cad", native_path)
        evidence.artifact("step", step_path)
        evidence.artifact("review-report", report_path)
        status = report["evaluation"]["status"]
        evidence.check("automatic-review", status != "fail", expected="pass/warn", actual=status)
        if status == "fail":
            raise RuntimeError(f"review failed: {report_path}")

        journal.transition(
            Stage.ACCEPTED,
            "Automatic gates passed; previews still require human inspection",
        )
        evidence.finalize("accepted")
        journal.save(output_dir / "workflow.json")
    except Exception as exc:
        if journal.stage in {Stage.EXECUTING, Stage.REVIEWING}:
            journal.transition(Stage.RECOVERING, "Execution or review failed", error=repr(exc))
        evidence.event("workflow", "fail", str(exc), exception_type=type(exc).__name__)
        evidence.finalize("failed")
        journal.save(output_dir / "workflow.json")
        raise
    finally:
        if session is not None and model is not None:
            session.close(model)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path.cwd() / "output" / "mounting-plate")
    args = parser.parse_args()
    build(args.output_dir.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

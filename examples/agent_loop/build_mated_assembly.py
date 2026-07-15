"""Build two generic parts and verify a real three-plane mated assembly."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))

from sw_assembly import (
    add_component,
    add_mate_entities,
    component_faces,
    fix_component,
    is_component_fixed,
    is_component_fully_constrained,
    surface_data,
)
from sw_connect import get_com_member, mm, rebuild_document
from sw_evidence import EvidenceRecorder
from sw_part import extrude_boss, sketch, sketch_circle
from sw_resource_guard import assert_can_start
from sw_review import run_review
from sw_session import SolidWorksSession


def _make_ring(session: SolidWorksSession, path: Path):
    model = session.new_part()
    with sketch(model, "Front Plane") as sketch_name:
        sketch_circle(model, 0, 0, mm(30))
        sketch_circle(model, 0, 0, mm(6))
    if extrude_boss(model, sketch_name, mm(10)) is None:
        raise RuntimeError("ring extrusion returned None")
    rebuild_document(model)
    session.save(model, str(path))
    return model


def _make_pin(session: SolidWorksSession, path: Path):
    model = session.new_part()
    with sketch(model, "Front Plane") as sketch_name:
        sketch_circle(model, 0, 0, mm(5))
    if extrude_boss(model, sketch_name, mm(20)) is None:
        raise RuntimeError("pin extrusion returned None")
    rebuild_document(model)
    session.save(model, str(path))
    return model


def _face_records(component):
    return [(face, surface_data(face)) for face in component_faces(component)]


def _cylinder_face(records, radius_mm: float):
    matches = [
        face
        for face, data in records
        if data.get("type") == "cylinder"
        and abs(float(data.get("radius_mm", -1)) - radius_mm) <= 0.05
    ]
    if len(matches) != 1:
        raise RuntimeError(f"expected one cylinder at radius {radius_mm} mm, found {len(matches)}")
    return matches[0]


def _front_plane_face(records):
    planes = [
        (face, data)
        for face, data in records
        if data.get("type") == "plane" and abs(float(data["normal"][2])) > 0.9
    ]
    if not planes:
        raise RuntimeError("no axial planar face found")
    return min(planes, key=lambda item: float(item[1]["root_mm"][2]))[0]


def build(output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    evidence = EvidenceRecorder(
        "mated-assembly-demo",
        output_dir / "evidence.json",
        request={"assembly": "ring and clearance pin", "required_real_mates": 2},
    )
    decision = assert_can_start("solidworks", allow_reuse=True)
    evidence.event("preflight", "pass", decision.reason, reuse=decision.reuse_existing)

    session = None
    assembly = None
    source_models = []
    try:
        session = SolidWorksSession()
        ring_path = output_dir / "datum_ring.sldprt"
        pin_path = output_dir / "clearance_pin.sldprt"
        ring_model = _make_ring(session, ring_path)
        source_models.append(ring_model)
        pin_model = _make_pin(session, pin_path)
        source_models.append(pin_model)

        assembly = session.new_assembly()
        ring = add_component(assembly, str(ring_path), 0, 0, 0)
        pin = add_component(assembly, str(pin_path), 0, 0, 0)
        if ring is None or pin is None:
            raise RuntimeError("assembly component insertion failed")
        if not is_component_fixed(ring):
            fix_component(assembly, ring)

        ring_faces = _face_records(ring)
        pin_faces = _face_records(pin)
        mates = [
            add_mate_entities(
                assembly,
                _cylinder_face(ring_faces, 6.0),
                _cylinder_face(pin_faces, 5.0),
                mate_type=1,
                lock_rotation=True,
            ),
            add_mate_entities(
                assembly,
                _front_plane_face(ring_faces),
                _front_plane_face(pin_faces),
                mate_type=0,
            ),
        ]
        rebuild_document(assembly)
        assembly_path = output_dir / "ring_pin_assembly.sldasm"
        step_path = output_dir / "ring_pin_assembly.step"
        session.save(assembly, str(assembly_path))
        session.export(assembly, str(step_path))

        report, report_path = run_review(
            assembly,
            output_dir / "review",
            basename="ring_pin_assembly",
            expected_outputs=[assembly_path, step_path],
        )
        constrained_status = int(get_com_member(pin, "GetConstrainedStatus"))
        evidence.check("real-mate-count", len(mates) == 2, expected=2, actual=len(mates))
        evidence.check(
            "pin-fully-constrained",
            is_component_fully_constrained(pin),
            expected=3,
            actual=constrained_status,
        )
        evidence.check(
            "automatic-review",
            report["evaluation"]["status"] != "fail",
            expected="pass/warn",
            actual=report["evaluation"]["status"],
        )
        for kind, path in (
            ("ring-part", ring_path),
            ("pin-part", pin_path),
            ("native-assembly", assembly_path),
            ("assembly-step", step_path),
            ("review-report", report_path),
        ):
            evidence.artifact(kind, path)
        evidence.finalize("accepted")
    except Exception as exc:
        evidence.event("workflow", "fail", str(exc), exception_type=type(exc).__name__)
        evidence.finalize("failed")
        raise
    finally:
        if session is not None and assembly is not None:
            session.close(assembly)
        if session is not None:
            for source_model in source_models:
                try:
                    session.close(source_model)
                except Exception:
                    pass


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=Path.cwd() / "output" / "mated-assembly")
    args = parser.parse_args()
    build(args.output_dir.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

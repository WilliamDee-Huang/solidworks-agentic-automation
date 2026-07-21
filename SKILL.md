---
name: solidworks-agentic-automation
description: "Agent-oriented SolidWorks automation for Windows using Python COM. Use it to create or edit parts, build real mated assemblies, export CAD, review previews, recover from COM failures, and record reproducible evidence while enforcing a single heavyweight CAD/CAE instance."
---

# SolidWorks Agentic Automation

Use this skill when an agent must operate SolidWorks as a tool, not merely write a macro.
The required result is a reproducible CAD artifact plus evidence that it was rebuilt,
saved, exported, and visually reviewed.

This is a reusable orchestration pattern, not a domain model. Keep project-specific
geometry, dimensions, materials, loads, optimization objectives, and solver adapters in
a sibling domain adapter. See `docs/domain-adapters.md` and
`templates/domain-adapter/`.

## Capability gate

Before claiming that SolidWorks was controlled or that any artifact was created, prove
that the current runtime can:

- execute a real local shell and Python process;
- access the requested Windows output directory;
- import the required COM dependencies; and
- connect to `SldWorks.Application` in the same interactive Windows session as
  SolidWorks.

Run `python scripts/sw_preflight.py --no-install` and inspect its actual output. If the
runtime cannot execute the command, cannot reach the user's filesystem, or cannot access
the SolidWorks COM session, stop and state that the current environment can only provide
instructions or source code. Uploading this repository as chat knowledge does not grant
local shell, filesystem, COM, or desktop access.

Never claim that a file was generated, verified, attached, uploaded, or made downloadable
unless a tool actually created it and the agent inspected its absolute path, size, and
modification time. Do not present plain text as a download link, invent an attachment, or
direct the user to search a chat library for an artifact that the current runtime did not
attach. Keep the requested filename consistent from creation through delivery.

## Operating contract

Before changing CAD, establish:

- source model and whether it may be modified; default to a working copy;
- geometric invariants, interfaces, units, tolerances, and material assumptions;
- expected outputs such as `.SLDPRT`, `.SLDASM`, STEP, STL, drawings, or previews;
- acceptance checks, including body count, rebuild errors, mates, interference, and envelope;
- unknown values, recorded as `null` instead of guessed dimensions.

Never overwrite the user's only source model. Keep source, generated CAD, exports,
previews, and evidence reports as separate artifacts.

## Agent loop

1. Run `python scripts/sw_preflight.py --no-install` to inspect the environment.
2. Run `python scripts/sw_resource_guard.py --target solidworks --allow-reuse`.
3. Convert the request into explicit inputs, constraints, outputs, and checks.
4. Prefer deterministic Python helpers in `scripts/` over generated VBA.
5. Execute one small modeling stage at a time and check every COM return value.
6. Rebuild, save, export, and run `sw_review.run_review()`.
7. Inspect preview images. Rule-based review cannot prove geometric intent.
8. If a step fails, classify it before retrying: environment, selection, geometry,
   rebuild, export, path/encoding, dialog, timeout, or resource conflict.
9. Change one variable, retry from the earliest uncertain stage, and record the event.
10. Finish only when required artifacts and acceptance evidence exist, and report their
    verified absolute paths, sizes, and modification times.

Use `scripts/sw_evidence.py` for atomic JSON evidence and
`scripts/sw_agent_loop.py` for workflow state transitions. See
`docs/agent-loop.md` for the full state machine.

## Core modules

| Need | Module |
|---|---|
| Environment and COM checks | `scripts/sw_preflight.py` |
| Single-instance CAD/CAE guard | `scripts/sw_resource_guard.py` |
| Connection and document lifecycle | `scripts/sw_connect.py`, `scripts/sw_session.py` |
| Sketches and part features | `scripts/sw_part.py` |
| Components and real mates | `scripts/sw_assembly.py` |
| Appearance and material display | `scripts/sw_appearance.py` |
| Drawings | `scripts/sw_drawing.py` |
| STEP/STL/IGES/PDF/DXF export | `scripts/sw_export.py` |
| Multi-view preview and review report | `scripts/sw_review.py` |
| Structured evidence | `scripts/sw_evidence.py` |
| Guarded generated VBA | `scripts/sw_macro_guard.py` |

## Minimal part workflow

```python
import sys
sys.path.insert(0, r"PATH_TO_SKILL/scripts")

from sw_connect import mm, rebuild_document
from sw_part import sketch, sketch_circle, extrude_boss
from sw_review import run_review
from sw_session import SolidWorksSession

session = SolidWorksSession()
model = session.new_part()

with sketch(model, "Front Plane") as sketch_name:
    sketch_circle(model, 0, 0, mm(25))

feature = extrude_boss(model, sketch_name, mm(50))
if feature is None:
    raise RuntimeError("Boss extrusion returned None")

rebuild_document(model)
session.save(model, r"C:\cad-output\cylinder.sldprt")
session.export(model, r"C:\cad-output\cylinder.step")
report, report_path = run_review(
    model,
    r"C:\cad-output\review",
    basename="cylinder",
    expected_outputs=[
        r"C:\cad-output\cylinder.sldprt",
        r"C:\cad-output\cylinder.step",
    ],
)
if report["evaluation"]["status"] == "fail":
    raise RuntimeError(f"CAD review failed: {report_path}")
```

Replace `PATH_TO_SKILL` with the installed skill directory. SolidWorks API lengths
are meters; use `mm()` and `deg()` at the boundary.

## Part modeling rules

- Store the returned feature or `ActiveSketch.Name`; do not guess localized names.
- Select the exact profile or returned feature object before creating dependent features.
- Treat `None`, `False`, a nonzero error code, unexpected suppression, or unexpected
  body count as failure even if a STEP file was written.
- For edits to historical feature trees, preserve dimension identity until its geometric
  meaning is verified in the UI.
- Use `rebuild_document(model)` because some dynamic COM wrappers expose
  `EditRebuild3` as a property instead of a callable method.
- After every topology change, check rebuild status, body count, envelope, interfaces,
  output timestamp, output size, and previews.
- See `references/part-modeling.md` and `references/troubleshooting.md`.

## Assembly rules

- `AddComponent4(x, y, z)` is only an initial placement. It does not create an assembly.
- Fix one datum component, then add engineering mates to the remaining components.
- A coaxial stepped interface normally needs a concentric cylindrical mate and a
  coincident planar mate. Lock concentric rotation when required.
- Accept `AddMate5` only when the returned mate is non-null and its by-ref error status
  reports success.
- Verify final transforms, analytical gaps, degrees of freedom, interference, rebuild,
  STEP export, and assembly previews.
- If an expensive interference scan is skipped, record `skipped=true` and the reason;
  never report a skipped scan as zero interference.
- See `references/assembly.md`.

## Resource guard

- Never open multiple SolidWorks windows for batch work.
- Never run SolidWorks and ANSYS/Mechanical simultaneously on a memory-limited machine.
- Reuse the active SolidWorks instance when it belongs to the current job.
- Generate CAD cases sequentially. Close documents and exit SolidWorks before a large
  CAE solve unless the user explicitly needs it kept open.
- Inspect process state, logs, and visible dialogs before declaring a long rebuild stuck.
- Do not terminate processes owned by another task automatically.

## Failure recovery

- Prefer a saved UTF-8 `.py` file over long inline PowerShell when paths are non-ASCII.
- Log selected entity count, type, coordinates, selection mark, feature return value,
  error code, body count, and output file metadata.
- Probe uncertain COM methods in a minimal script and verify the official SolidWorks API
  signature before integrating them into a large workflow.
- For optional arrays and by-ref values, use explicit COM `VARIANT` types.
- If geometry fails repeatedly, simplify or split the local feature while preserving
  overlap and design intent. Do not relaunch the same invalid geometry indefinitely.
- A busy SolidWorks process with increasing CPU may still be rebuilding. Check for modal
  dialogs and evidence of progress before recovery.
- See `docs/com-survival-guide.md` and `references/troubleshooting.md`.

## Generated macro policy

Python COM helpers are the default. If generated VBA is necessary, pass it through
`sw_macro_guard.validate_vba_macro()` and use bounded retries. A local deterministic
template may be used only when it represents the requested geometry; never report the
fallback as the requested model without review.

## Completion evidence

A successful run should include:

- source provenance and requested constraints;
- generated native CAD and requested neutral exports;
- rebuild and feature checks;
- body/component count and assembly mate checks where applicable;
- output timestamps and sizes;
- isometric plus orthographic previews;
- structured event/evidence JSON;
- explicit manual visual-review result and any residual uncertainty.

Run `python scripts/validate_skill.py` before sharing or publishing the skill.

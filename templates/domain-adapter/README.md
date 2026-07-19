# Domain Adapter Template

This template is a starting point for a project-specific SolidWorks adapter. It is
deliberately generic: replace the placeholder fields and keep private CAD, solver
results, and local paths outside the reusable core repository.

## Quick start

1. Copy this directory to a separate project directory.
2. Edit `adapter.yaml` and replace only confirmed values. Leave unknowns as `null`.
3. Implement `build_domain_model()` in `adapter.py` using the core `scripts/` modules.
4. Run the core preflight and validation commands from the parent repository.
5. Add a domain-specific acceptance check before calling the run accepted.

The template loader uses PyYAML. Install it in the domain adapter environment:

```powershell
python -m pip install PyYAML
```

```powershell
python scripts/sw_preflight.py --no-install
python scripts/validate_skill.py
```

## What belongs here

- named interfaces and project tolerances;
- deterministic sketches/features/configurations;
- domain-specific input parsing and optimization/CAE handoff;
- private CAD and evidence paths;
- tests for domain invariants.

## What does not belong in the reusable core

- a single customer's dimensions or source CAD;
- personal Windows paths, credentials, or license files;
- experimental loads, material allowables, or unpublished results;
- a model generator that only works for one feature tree.

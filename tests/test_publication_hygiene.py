from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TEXT_SUFFIXES = {".md", ".py", ".json", ".yaml", ".yml", ".toml", ".txt"}
FORBIDDEN = tuple(
    "".join(parts)
    for parts in (
        ("C:\\Users\\", "Administrator"),
        ("ESMID", "-"),
        ("ES-BATCH", "-K"),
        ("7006", "AC"),
        ("elastic_support", "_agent"),
    )
)


def test_public_files_do_not_contain_private_project_markers():
    findings = []
    for path in ROOT.rglob("*"):
        if any(part.startswith(".smoke-output") for part in path.parts):
            continue
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for marker in FORBIDDEN:
            if marker in text:
                findings.append(f"{path.relative_to(ROOT)}: {marker}")
    assert not findings, "private/project-specific markers found:\n" + "\n".join(findings)


def test_public_docs_do_not_contain_replacement_characters():
    findings = []
    for path in ROOT.rglob("*"):
        if any(part.startswith(".smoke-output") for part in path.parts):
            continue
        if not path.is_file() or path.suffix.lower() not in TEXT_SUFFIXES:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        if chr(0xFFFD) in text:
            findings.append(str(path.relative_to(ROOT)))
    assert not findings, "replacement characters found in public text files:\n" + "\n".join(findings)

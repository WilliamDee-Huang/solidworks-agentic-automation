from sw_resource_guard import ProcessInfo, evaluate_launch, parse_tasklist_csv


def test_parse_tasklist_csv():
    output = '"SLDWORKS.exe","1234","Console","1","100,000 K"\n'
    assert parse_tasklist_csv(output) == [ProcessInfo("sldworks.exe", 1234)]


def test_allows_clean_solidworks_launch():
    decision = evaluate_launch("solidworks", ["explorer.exe"])
    assert decision.allowed
    assert not decision.reuse_existing


def test_reuses_one_existing_solidworks_instance_only_when_explicit():
    blocked = evaluate_launch("solidworks", ["SLDWORKS.exe"])
    allowed = evaluate_launch("solidworks", ["SLDWORKS.exe"], allow_reuse=True)
    assert not blocked.allowed
    assert allowed.allowed
    assert allowed.reuse_existing


def test_blocks_solidworks_while_ansys_is_running():
    decision = evaluate_launch("solidworks", ["Mechanical.exe"])
    assert not decision.allowed
    assert decision.conflicting_processes == ("mechanical.exe",)


def test_blocks_ansys_while_solidworks_is_running():
    decision = evaluate_launch("ansys", ["SLDWORKS.exe"])
    assert not decision.allowed

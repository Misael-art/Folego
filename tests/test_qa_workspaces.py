import json
import os
import subprocess

from folego.actions.qa_workspaces import status
from folego.adapters.qa_workspaces import inventory


def test_review_preserves_cited_interrupted_and_latest_evidence(tmp_path):
    base = tmp_path / ".scratch/dev-tests"
    base.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", str(tmp_path)], check=True)
    (tmp_path / "handoff.md").write_text("Evidence: run-00000002\n")
    subprocess.run(["git", "-C", str(tmp_path), "add", "handoff.md"], check=True)

    for index, result in enumerate(("passed", "passed", "interrupted", "passed", "failed"), 1):
        run = base / f"run-{index:08d}"
        run.mkdir()
        (run / "run.json").write_text(json.dumps(dict(
            profile="headless", status=result, uid=os.getuid(), workspace=str(run),
            runner_pid=1, started=index, exit_code=int(result == "failed"),
        )))
    (base / "run-00000006").mkdir()  # no receipt
    before = {path: path.read_bytes() for path in base.glob("*/run.json")}
    report = status(tmp_path)
    assert report["state"] == "parcial"
    assert report["releasable"] == ["run-00000001"]
    assert [row["state"] for row in report["runs"] if row["keep"]] == [
        "desconhecido", "referenciado", "pendente", "aprovada-mais-recente", "mais-recente",
    ]
    assert before == {path: path.read_bytes() for path in base.glob("*/run.json")}


def test_missing_workspace_and_symbolic_root_are_distinct(tmp_path):
    assert inventory(tmp_path)["releasable"] == []
    (tmp_path / ".scratch").mkdir()
    (tmp_path / ".scratch/dev-tests").symlink_to(tmp_path / "missing")
    assert status(tmp_path)["state"] == "desconhecido"

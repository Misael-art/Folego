import errno
from pathlib import Path
from unittest.mock import Mock

import pytest

from folego import cli
from folego.actions import accessibility
from folego.safely import job_layout, jobtemp


@pytest.fixture
def job_root(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    root = tmp_path / "jobs"
    mounts, error = jobtemp.read_mounts_checked()
    assert not error
    legacy = jobtemp.prepare_job_environment(root=root, mounts=mounts, max_runs=1)
    manifest = Path(legacy["FOLEGO_RUN_MANIFEST"])
    (manifest.parent / "general" / "result").write_text("preserve")
    return root, manifest, mounts


def use_btrfs_fixture(root, monkeypatch):
    try:
        job_layout.btrfs_identity(root)
    except OSError as exc:
        if exc.errno != errno.ENOTTY:
            raise
        # Other CI filesystems still exercise the migration contract.
        def fixture_identity(path):
            return {"fsid": "1" * 32, "handle": f"{path.stat().st_ino:016x}" + "0" * 24}

        monkeypatch.setattr(job_layout, "btrfs_identity", fixture_identity)
        monkeypatch.setattr(jobtemp, "btrfs_identity", fixture_identity)


def test_migrated_root_keeps_legacy_paths_and_excludes_complete_jobs_from_slots(job_root, monkeypatch, capsys):
    root, legacy, mounts = job_root
    use_btrfs_fixture(root, monkeypatch)
    original = legacy.read_bytes()
    args = ["jobs", "migrate", "--root", str(root), "--json"]
    assert cli.main(args) == 0
    assert not (root / job_layout.LAYOUT).exists()
    assert cli.main([*args, "--confirmar"]) == 0, capsys.readouterr().out
    layout = job_layout.read_layout(root)
    assert layout["state"] == "active"
    assert jobtemp.migrate_job_root(root, confirm=True)["operation_id"] == layout["operation_id"]

    temp = jobtemp.prepare_job_environment(root=root, mounts=mounts, max_runs=1)
    manifest = Path(temp["FOLEGO_RUN_MANIFEST"])
    assert manifest.parent.parent == job_layout.store_for(root)
    assert jobtemp._manifest(manifest)["schema"] == 3
    with pytest.raises(jobtemp.JobTempCapacityError, match="ativas ou incertas"):
        jobtemp.prepare_job_environment(root=root, mounts=mounts, max_runs=1)

    value = jobtemp._manifest(manifest)
    child = {"pid": 1234567, "start_ticks": 10, "boot_id": accessibility.read_boot_id()}
    value.update(state="complete", child=child, session=child["pid"])
    accessibility.save_object(manifest, value)
    monkeypatch.setattr(jobtemp, "_consumers", Mock(side_effect=OSError("referências incompletas")))
    assert jobtemp.retain_completed(root)["blocked"]
    status = jobtemp.retention_status(root)
    assert (status["runs"], status["history_in_place"], status["legacy_count"]) == (0, 1, 1)
    assert jobtemp.recover_retained(root, manifest.parent.name)["path"] == str(manifest.parent)
    jobtemp.prepare_job_environment(root=root, mounts=mounts, max_runs=1)
    assert legacy.read_bytes() == original
    assert (legacy.parent / "general" / "result").read_text() == "preserve"


def test_interrupted_layout_resumes_and_rejects_replaced_execution_store(job_root, monkeypatch):
    root, legacy, _ = job_root
    use_btrfs_fixture(root, monkeypatch)
    with monkeypatch.context() as interrupted:
        interrupted.setattr(job_layout, "fsync_dir", Mock(side_effect=OSError("interrupted")))
        with pytest.raises(OSError, match="interrupted"):
            jobtemp.migrate_job_root(root, confirm=True)
    intent = job_layout.read_layout(root)
    assert intent["state"] == "prepared"
    with pytest.raises(OSError, match="pendente"):
        job_layout.store_for(root)
    result = jobtemp.migrate_job_root(root, confirm=True)
    assert result["operation_id"] == intent["operation_id"]
    store = Path(result["execution_store"])
    store.rename(root / "preserved")
    store.mkdir(mode=0o700)
    with pytest.raises(OSError, match="identidade"):
        job_layout.store_for(root)
    assert legacy.exists()

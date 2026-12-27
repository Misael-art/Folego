import errno
import os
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


@pytest.fixture
def full_registry(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_STATE_HOME", str(tmp_path / "state"))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path / "data"))
    monkeypatch.setenv("TMPDIR", str(tmp_path / "task"))
    monkeypatch.delenv("FOLEGO_JOB_ROOT", raising=False)
    monkeypatch.setattr(jobtemp, "MAX_ROOTS", 1)
    default = tmp_path / "data/folego/job-tmp"
    new = tmp_path / "task/folego-jobs"
    new.parent.mkdir(mode=0o700)
    mounts, error = jobtemp.read_mounts_checked()
    assert not error
    jobtemp.prepare_job_environment(root=default, mounts=mounts)
    use_btrfs_fixture(default, monkeypatch)
    return default, new, mounts


def test_new_implicit_tmpdir_reuses_only_the_registered_migrated_default(full_registry, monkeypatch):
    default, new, mounts = full_registry
    assert jobtemp.select_job_root(os.environ, mounts) == (new, False)
    with pytest.raises(jobtemp.JobTempCapacityError, match="cadastro"):
        jobtemp.prepare_job_environment(mounts=mounts)
    jobtemp.migrate_job_root(default, confirm=True)
    store = job_layout.store_for(default)
    assert jobtemp.select_job_root(os.environ, mounts) == (default, True)
    jobtemp.check_job_capacity(default, os.environ, mounts)
    assert not new.exists() and not list(store.iterdir())
    result = jobtemp.prepare_job_environment(mounts=mounts, expected_root=default)
    assert Path(result["FOLEGO_RUN_MANIFEST"]).parent.parent == store
    assert not new.exists()
    monkeypatch.setattr(jobtemp, "MAX_RUNS", 1)
    with pytest.raises(jobtemp.JobTempCapacityError, match="ativas ou incertas"):
        jobtemp.check_job_capacity(default, os.environ, mounts)
    with pytest.raises(jobtemp.JobTempCapacityError, match="cadastro"):
        jobtemp.prepare_job_environment(root=new, mounts=mounts)
    monkeypatch.setenv("FOLEGO_JOB_ROOT", str(new))
    with pytest.raises(jobtemp.JobTempCapacityError, match="cadastro"):
        jobtemp.prepare_job_environment(mounts=mounts)
    assert not new.exists()


def test_existing_or_changed_job_storage_is_never_redirected(full_registry):
    default, new, mounts = full_registry
    jobtemp.migrate_job_root(default, confirm=True)
    assert jobtemp.select_job_root(os.environ, mounts) == (default, True)
    new.mkdir(mode=0o700)
    assert jobtemp.select_job_root(os.environ, mounts) == (new, False)
    with pytest.raises(OSError, match="destino mudou"):
        jobtemp.prepare_job_environment(mounts=mounts, expected_root=default)
    assert not list(new.iterdir())
    new.rmdir()
    new.symlink_to(default)
    with pytest.raises(OSError, match="simbólico"):
        jobtemp.prepare_job_environment(mounts=mounts)
    new.unlink()
    default.chmod(0o755)
    with pytest.raises(OSError, match="privada"):
        jobtemp.prepare_job_environment(mounts=mounts)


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


def test_rotation_preserves_paths_and_counts_unresolved_jobs(job_root, monkeypatch):
    root, _, mounts = job_root
    use_btrfs_fixture(root, monkeypatch)
    monkeypatch.setattr(jobtemp, "MAX_STORED_RUNS", 2)
    jobtemp.migrate_job_root(root, confirm=True)

    def allocate(limit=2):
        env = jobtemp.prepare_job_environment(root=root, mounts=mounts, max_runs=limit)
        return Path(env["FOLEGO_RUN_MANIFEST"])

    first = allocate()
    value = jobtemp._manifest(first)
    child = {"pid": 1234567, "start_ticks": 10, "boot_id": accessibility.read_boot_id()}
    value.update(state="complete", child=child, session=child["pid"])
    accessibility.save_object(first, value)
    payload = first.parent / "general" / "result"
    payload.write_text("keep")
    pending = allocate()
    before = (root / job_layout.LAYOUT).read_bytes()
    jobtemp.check_job_capacity(root, {}, mounts)
    with pytest.raises(jobtemp.JobTempCapacityError, match="ativas"):
        allocate(1)
    assert (root / job_layout.LAYOUT).read_bytes() == before
    new = allocate()
    assert new.parent.parent != first.parent.parent
    assert pending.exists() and payload.read_text() == "keep"
    assert jobtemp.recover_retained(root, first.parent.name)["path"] == str(first.parent)
    status = jobtemp.retention_status(root)
    assert (status["store_count"], status["runs"], status["history_in_place"]) == (2, 2, 1)
    with pytest.raises(jobtemp.JobTempCapacityError, match="ativas"):
        allocate()


def test_rotation_resumes_with_same_intent_and_stops_at_budget(job_root, monkeypatch):
    root, _, mounts = job_root
    use_btrfs_fixture(root, monkeypatch)
    monkeypatch.setattr(jobtemp, "MAX_STORED_RUNS", 1)
    jobtemp.migrate_job_root(root, confirm=True)
    jobtemp.prepare_job_environment(root=root, mounts=mounts)
    with monkeypatch.context() as interrupted:
        interrupted.setattr(job_layout, "fsync_dir", Mock(side_effect=OSError("interrupted")))
        with pytest.raises(OSError, match="interrupted"):
            jobtemp.prepare_job_environment(root=root, mounts=mounts)
    intent = job_layout.read_layout(root)
    assert jobtemp.migrate_job_root(root, confirm=True)["operation_id"] == intent["operation_id"]
    for _ in range(job_layout.MAX_STORES - 1):
        jobtemp.prepare_job_environment(root=root, mounts=mounts)
    with pytest.raises(jobtemp.JobTempCapacityError, match="histórico"):
        jobtemp.check_job_capacity(root, {}, mounts)


def test_full_store_respects_auditor_and_detects_missing_history(job_root, monkeypatch):
    root, _, mounts = job_root
    use_btrfs_fixture(root, monkeypatch)
    monkeypatch.setattr(jobtemp, "MAX_STORED_RUNS", 1)
    jobtemp.migrate_job_root(root, confirm=True)
    jobtemp.prepare_job_environment(root=root, mounts=mounts)
    with monkeypatch.context() as audit:
        audit.setattr("folego.audit_profile.normal", lambda: False)
        with pytest.raises(jobtemp.JobTempCapacityError):
            jobtemp.prepare_job_environment(root=root, mounts=mounts)
    assert len(job_layout.stores_for(root)) == 1
    jobtemp.prepare_job_environment(root=root, mounts=mounts)
    layout = job_layout.read_layout(root)
    del layout["previous"]
    accessibility.save_object(root / job_layout.LAYOUT, layout)
    with pytest.raises(OSError, match="divergente"):
        jobtemp.check_job_capacity(root, {}, mounts)


def _finished(root, mounts, *, finished=1):
    env = jobtemp.prepare_job_environment(root=root, mounts=mounts)
    path = Path(env["FOLEGO_RUN_MANIFEST"])
    value = jobtemp._manifest(path)
    child = {"pid": 1234567, "start_ticks": 10, "boot_id": accessibility.read_boot_id()}
    value.update(state="complete", child=child, session=child["pid"], finished_at=finished)
    accessibility.save_object(path, value)
    return path.parent


def test_closed_generations_never_fill_active_window_with_opaque_proc(job_root, monkeypatch):
    root, _, mounts = job_root
    use_btrfs_fixture(root, monkeypatch)
    monkeypatch.setattr(jobtemp, "MAX_STORED_RUNS", 1)
    monkeypatch.setattr(jobtemp, "_consumers", Mock(side_effect=OSError("opaque")))
    jobtemp.migrate_job_root(root, confirm=True)
    runs = []
    for _ in range(job_layout.MAX_STORES * 3):
        jobtemp.check_job_capacity(root, {}, mounts)
        runs.append(_finished(root, mounts))
    status = jobtemp.retention_status(root)
    assert status["store_count"] == 1 and status["closed_store_count"] == len(runs) - 1
    assert jobtemp.maintain_registered(cursor=1)["blocked"]
    assert all((run / "run.json").exists() for run in runs)
    assert jobtemp.recover_retained(root, runs[0].name)["path"] == str(runs[0])
    runs[0].parent.rename(root / "preserved")
    with pytest.raises(OSError, match="divergente"):
        jobtemp.check_job_capacity(root, {}, mounts)


def test_prune_only_certified_old_empty_unreferenced_runs(job_root, monkeypatch):
    import time
    from folego.actions.tmpfs import holders
    from folego.safely import job_prune

    root, _, mounts = job_root
    use_btrfs_fixture(root, monkeypatch)
    monkeypatch.setattr(jobtemp, "MAX_STORED_RUNS", 7)
    jobtemp.migrate_job_root(root, confirm=True)
    empty, data, link, held, marked, fixture = [_finished(root, mounts) for _ in range(6)]
    recent = _finished(root, mounts, finished=time.time())
    (data / "general" / "result").write_text("keep")
    (fixture / "pytest-root" / "test").mkdir()
    (link / "general").rmdir()
    (link / "general").symlink_to(data / "general")
    monkeypatch.setattr(jobtemp, "_consumers", lambda: (set(), {marked.name}, {1234}))
    index = holders.HolderIndex({str(held / "general"): (1234,)}, 1, 1)
    monkeypatch.setattr(holders, "holder_index", lambda **kw: index)
    _finished(root, mounts)
    assert jobtemp.maintain_registered(cursor=1)["removed"] == 1
    assert not empty.exists()
    assert (data / "general" / "result").read_text() == "keep"
    assert all((run / "run.json").exists() for run in (data, fixture, recent, link, held, marked))
    assert jobtemp.retention_status(root)["cleanup"][0]["removed"] == 1
    assert job_prune.collect(root, data.parent) == 0


def test_partial_references_and_interruption_do_not_replay(job_root, monkeypatch):
    from folego.actions.tmpfs import holders
    from folego.safely import job_prune

    root, _, mounts = job_root
    use_btrfs_fixture(root, monkeypatch)
    monkeypatch.setattr(jobtemp, "MAX_STORED_RUNS", 1)
    jobtemp.migrate_job_root(root, confirm=True)
    old = _finished(root, mounts)
    monkeypatch.setattr(jobtemp, "_consumers", lambda: (set(), set(), {1234}))
    monkeypatch.setattr(holders, "holder_index", lambda **kw: holders.HolderIndex({}, 1, 0, "partial"))
    _finished(root, mounts)
    assert jobtemp.maintain_registered(cursor=1)["blocked"]
    assert old.exists()
    monkeypatch.setattr(holders, "holder_index", lambda **kw: holders.HolderIndex({}, 1, 0))
    with monkeypatch.context() as interrupted:
        interrupted.setattr(job_prune, "_remove", Mock(side_effect=OSError("interrompido")))
        assert jobtemp._clean_area(root, old.parent)["blocked"]
    assert "incerta" in jobtemp._clean_area(root, old.parent)["reason"]
    assert old.exists()
    jobtemp.check_job_capacity(root, {}, mounts)


def test_monitor_recycles_same_area_respects_auditor_and_batch(job_root, monkeypatch):
    from folego.actions.tmpfs import holders
    from folego.safely import job_prune

    root, _, mounts = job_root
    use_btrfs_fixture(root, monkeypatch)
    jobtemp.migrate_job_root(root, confirm=True)
    monkeypatch.setattr(jobtemp, "MAX_STORED_RUNS", 2)
    monkeypatch.setattr(job_prune, "BATCH", 1)
    monkeypatch.setattr(jobtemp, "_consumers", lambda: (set(), set(), {1234}))
    monkeypatch.setattr(holders, "holder_index", lambda **kw: holders.HolderIndex({}, 1, 0))
    original = job_layout.store_for(root)
    _finished(root, mounts)
    with monkeypatch.context() as audit:
        audit.setattr("folego.audit_profile.normal", lambda: False)
        assert jobtemp.maintain_registered()["blocked"]
    for _ in range(10):
        _finished(root, mounts)
        assert jobtemp.maintain_registered()["removed"] == 1
        assert job_layout.store_for(root) == original
    report = jobtemp.retention_status(root)
    assert report["stored_runs"] == 1 and report["cleanup"][0]["removed"] == 10


def test_late_consumer_and_new_payload_prevent_removal(job_root, monkeypatch):
    from folego.actions.tmpfs import holders

    root, _, mounts = job_root
    use_btrfs_fixture(root, monkeypatch)
    jobtemp.migrate_job_root(root, confirm=True)
    held, changed = _finished(root, mounts), _finished(root, mounts)
    monkeypatch.setattr(jobtemp, "_consumers", lambda: (set(), set(), {1234}))
    payload = changed / "general" / "new"

    def references(**kwargs):
        if (changed.parent / jobtemp.JOURNAL).exists():
            payload.write_text("preserve")
            return holders.HolderIndex({str(held): (1234,)}, 1, 1)
        return holders.HolderIndex({}, 1, 0)

    monkeypatch.setattr(holders, "holder_index", references)
    assert jobtemp.maintain_registered()["removed"] == 0
    assert payload.read_text() == "preserve" and (held / "run.json").exists()


def test_cli_maintenance_after_sixteenth_completion(job_root, monkeypatch):
    from folego.actions.tmpfs import holders

    root, _, mounts = job_root
    use_btrfs_fixture(root, monkeypatch)
    jobtemp.migrate_job_root(root, confirm=True)
    old = [_finished(root, mounts) for _ in range(15)]
    monkeypatch.setattr(jobtemp, "_consumers", lambda: (set(), set(), {1234}))
    monkeypatch.setattr(holders, "holder_index", lambda **kw: holders.HolderIndex({}, 1, 0))
    current = _finished(root, mounts)
    assert jobtemp.finish_job(current / "run.json", 1234567, certain=True, maintain=True)
    assert all(not run.exists() for run in old)
    assert current.exists() and jobtemp.retention_status(root)["stored_runs"] == 1


def test_unknown_receipt_and_hard_link_are_preserved(job_root, monkeypatch):
    root, _, mounts = job_root
    use_btrfs_fixture(root, monkeypatch)
    jobtemp.migrate_job_root(root, confirm=True)
    unknown, shared = _finished(root, mounts), _finished(root, mounts)
    path = unknown / "run.json"
    accessibility.save_object(path, {**jobtemp._manifest(path), "new_field": "keep"})
    (root.parent / "reference").hardlink_to(shared / "run.json")
    monkeypatch.setattr(jobtemp, "_consumers", Mock(side_effect=AssertionError("no candidates")))
    assert jobtemp.maintain_registered()["removed"] == 0
    assert path.exists() and (shared / "run.json").exists()


def test_protected_process_needs_two_verified_checks(job_root, monkeypatch):
    from folego.safely import job_references

    root, _, mounts = job_root
    use_btrfs_fixture(root, monkeypatch)
    jobtemp.migrate_job_root(root, confirm=True)
    first = _finished(root, mounts)
    second = _finished(root, mounts)

    def denied():
        raise OSError("protegido") from PermissionError("proc")

    calls = []

    def query(data, count):
        calls.append(data)
        assert len(data) == 1 + 16 * count and data[0] == count == 2
        assert first.name.encode() in data and second.name.encode() in data
        return b"\0\0" if len(calls) == 1 else b"\1\0"

    monkeypatch.setattr(jobtemp, "_consumers", denied)
    monkeypatch.setattr(job_references, "_query", query)
    assert jobtemp.maintain_registered()["removed"] == 1
    assert len(calls) == 2 and calls[0] == calls[1]
    assert sorted([first, second])[0].exists()
    assert not sorted([first, second])[1].exists()


@pytest.mark.parametrize("reply", [b"", b"\0\0", b"\2"])
def test_reference_probe_invalid_reply_is_not_permission(job_root, monkeypatch, reply):
    from folego.safely import job_references

    root, _, mounts = job_root
    use_btrfs_fixture(root, monkeypatch)
    jobtemp.migrate_job_root(root, confirm=True)
    run = _finished(root, mounts)
    monkeypatch.setattr(job_references, "_query", lambda *args: reply)
    with pytest.raises(OSError, match="incompleta"):
        job_references.verified_free([(run, (jobtemp._manifest(run / "run.json"),))])
    assert run.exists()


def test_untrusted_reference_endpoint_refused(tmp_path, monkeypatch):
    from folego.safely import job_references

    impostor = tmp_path / "socket"
    impostor.write_text("")
    monkeypatch.setattr(job_references, "SOCKET", impostor)
    with pytest.raises(OSError, match="identidade"):
        job_references._query(b"", 1)


def test_protected_process_lost_second_check_preserves_and_rechecks(job_root, monkeypatch):
    from folego.safely import job_references

    root, _, mounts = job_root
    use_btrfs_fixture(root, monkeypatch)
    jobtemp.migrate_job_root(root, confirm=True)
    run = _finished(root, mounts)

    def denied():
        raise OSError("protegido") from PermissionError("proc")

    monkeypatch.setattr(jobtemp, "_consumers", denied)
    query = Mock(side_effect=[b"\0", b"", b"\0", b"\0"])
    monkeypatch.setattr(job_references, "_query", query)
    assert jobtemp.maintain_registered()["blocked"] and run.exists()
    assert jobtemp.maintain_registered()["removed"] == 1
    assert query.call_count == 4 and not run.exists()

from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from folderbox import file_ops
from folderbox.file_ops import copy_items, create_folder, move_items, rename_item


def test_copy_file_and_generate_non_conflicting_name(tmp_path) -> None:
    source_dir = tmp_path / "source"
    destination = tmp_path / "destination"
    source_dir.mkdir()
    destination.mkdir()
    source = source_dir / "example.txt"
    source.write_text("folderbox", encoding="utf-8")

    first_copied, first_failures = copy_items([source], destination)
    second_copied, second_failures = copy_items([source], destination)

    assert first_failures == []
    assert second_failures == []
    assert first_copied == [destination / "example.txt"]
    assert second_copied == [destination / "example - 副本.txt"]
    assert second_copied[0].read_text(encoding="utf-8") == "folderbox"


def test_prevents_copying_directory_into_its_descendant(tmp_path) -> None:
    source = tmp_path / "source"
    child = source / "child"
    child.mkdir(parents=True)

    copied, failures = copy_items([source], child)

    assert copied == []
    assert len(failures) == 1
    assert failures[0][0] == source


def test_rename_item(tmp_path) -> None:
    source = tmp_path / "before.txt"
    source.write_text("content", encoding="utf-8")

    target = rename_item(source, "after.txt")

    assert target == tmp_path / "after.txt"
    assert target.exists()
    assert not source.exists()



def test_move_file(tmp_path) -> None:
    source_dir = tmp_path / "source"
    destination = tmp_path / "destination"
    source_dir.mkdir()
    destination.mkdir()
    source = source_dir / "move.txt"
    source.write_text("move me", encoding="utf-8")

    moved, failures = move_items([source], destination)

    assert failures == []
    assert moved == [destination / "move.txt"]
    assert moved[0].read_text(encoding="utf-8") == "move me"
    assert not source.exists()


def test_move_directory_into_same_folder_is_noop(tmp_path) -> None:
    source = tmp_path / "source"
    source.mkdir()

    moved, failures = move_items([source], tmp_path)

    assert failures == []
    assert moved == [source]
    assert source.exists()


def test_create_folder(tmp_path) -> None:
    created = create_folder(tmp_path, "Research")

    assert created == tmp_path / "Research"
    assert created.is_dir()


@pytest.mark.parametrize("operation", [copy_items, move_items])
def test_concurrent_transfers_keep_both_files(tmp_path, operation) -> None:
    destination = tmp_path / "destination"
    destination.mkdir()
    sources = []
    for index in range(2):
        directory = tmp_path / str(index)
        directory.mkdir()
        source = directory / "same.txt"
        source.write_text(str(index), encoding="utf-8")
        sources.append(source)

    barrier = Barrier(2)

    def transfer(source):
        barrier.wait(timeout=10)
        return operation([source], destination)

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(transfer, sources))
    assert all(not failures for _, failures in results)
    assert {path.name for path in destination.iterdir()} == {"same.txt", "same - 副本.txt"}
    assert {path.read_text(encoding="utf-8") for path in destination.iterdir()} == {"0", "1"}


def test_copy_does_not_truncate_late_collision(tmp_path, monkeypatch) -> None:
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    source = source_dir / "file.txt"
    source.write_text("source", encoding="utf-8")
    target = tmp_path / "file.txt"

    def collide(path, **kwargs):
        path.write_text("existing", encoding="utf-8")
        return path

    monkeypatch.setattr(file_ops, "get_available_copy_path", collide)
    copied, failures = copy_items([source], tmp_path)
    assert not copied
    assert len(failures) == 1
    assert target.read_text(encoding="utf-8") == "existing"


def test_failed_file_copy_removes_partial_output(tmp_path, monkeypatch) -> None:
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    source = source_dir / "file.txt"
    source.write_text("source", encoding="utf-8")

    def interrupted(reader, writer):
        writer.write(b"partial")
        raise OSError("simulated write failure")

    monkeypatch.setattr(file_ops.shutil, "copyfileobj", interrupted)
    copied, failures = copy_items([source], tmp_path)
    assert not copied
    assert len(failures) == 1
    assert not (tmp_path / source.name).exists()
    assert source.read_text(encoding="utf-8") == "source"


@pytest.mark.parametrize("operation", [copy_items, move_items])
def test_collision_name_uses_source_type(tmp_path, operation) -> None:
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    destination = tmp_path / "destination"
    destination.mkdir()
    source = source_dir / "reports.v1"
    source.mkdir()
    (destination / source.name).write_text("existing", encoding="utf-8")
    transferred, failures = operation([source], destination)
    assert not failures
    assert transferred == [destination / "reports.v1 - 副本"]
    assert transferred[0].is_dir()
    assert (destination / source.name).read_text(encoding="utf-8") == "existing"


def test_file_collision_with_directory_keeps_extension(tmp_path) -> None:
    source_dir = tmp_path / "source"
    source_dir.mkdir()
    source = source_dir / "report.txt"
    source.write_text("source", encoding="utf-8")
    (tmp_path / source.name).mkdir()
    copied, failures = copy_items([source], tmp_path)
    assert not failures
    assert copied == [tmp_path / "report - 副本.txt"]
    assert (tmp_path / source.name).is_dir()

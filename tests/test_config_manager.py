import json

from folderbox.config_manager import ConfigManager


def test_save_and_reload_config(tmp_path) -> None:
    config_path = tmp_path / "config.json"
    manager = ConfigManager(config_path)
    manager.set("windows", [{"folder": "D:/Work", "x": 12, "y": 34}])
    manager.save()

    reloaded = ConfigManager(config_path)
    assert reloaded.get("windows") == [{"folder": "D:/Work", "x": 12, "y": 34}]
    assert not (tmp_path / "config.json.tmp").exists()


def test_corrupt_config_falls_back_to_defaults(tmp_path) -> None:
    config_path = tmp_path / "config.json"
    config_path.write_text("{broken json", encoding="utf-8")

    manager = ConfigManager(config_path)

    assert manager.get("windows") == []


def test_saved_config_is_valid_json(tmp_path) -> None:
    config_path = tmp_path / "config.json"
    manager = ConfigManager(config_path)
    manager.set("windows", [])
    manager.save()

    assert json.loads(config_path.read_text(encoding="utf-8")) == {
        "windows": [],
        "workspaces": {},
        "workspace_layouts": {},
        "workspace_hotkeys": {},
        "workspace_checkpoints": {},
        "active_workspace": "",
        "snap_enabled": True,
    }


def test_workspace_state_round_trip(tmp_path) -> None:
    config_path = tmp_path / "config.json"
    manager = ConfigManager(config_path)
    workspace = {
        "Research": [
            {
                "folder": "D:/Research",
                "box_title": "Papers",
                "locked": True,
            }
        ]
    }
    manager.set("workspaces", workspace)
    manager.set("active_workspace", "Research")
    manager.save()

    reloaded = ConfigManager(config_path)

    assert reloaded.get("workspaces") == workspace
    assert reloaded.get("active_workspace") == "Research"



def test_workspace_layout_policy_round_trip(tmp_path) -> None:
    config_path = tmp_path / "config.json"
    manager = ConfigManager(config_path)
    manager.set("workspace_layouts", {"Research": "grid"})
    manager.save()

    reloaded = ConfigManager(config_path)

    assert reloaded.get("workspace_layouts") == {"Research": "grid"}



def test_workspace_hotkey_round_trip(tmp_path) -> None:
    config_path = tmp_path / "config.json"
    manager = ConfigManager(config_path)
    manager.set("workspace_hotkeys", {"Research": 1})
    manager.save()

    reloaded = ConfigManager(config_path)

    assert reloaded.get("workspace_hotkeys") == {"Research": 1}



def test_workspace_checkpoints_round_trip(tmp_path) -> None:
    config_path = tmp_path / "config.json"
    manager = ConfigManager(config_path)
    checkpoints = {
        "Research": [
            {
                "id": "checkpoint-1",
                "label": "Stable",
                "created_at": "2026-10-08T07:00:00+00:00",
                "windows": [{"folder": "D:/Research"}],
                "layout_mode": "grid",
            }
        ]
    }
    manager.set("workspace_checkpoints", checkpoints)
    manager.save()

    reloaded = ConfigManager(config_path)

    assert reloaded.get("workspace_checkpoints") == checkpoints


def test_config_recovers_previous_valid_snapshot(tmp_path) -> None:
    path = tmp_path / "config.json"
    manager = ConfigManager(path)
    manager.set("workspaces", {"Research": [{"box_title": "Papers"}]})
    manager.save()
    manager.set("workspaces", {"New": [{}]})
    manager.save()
    path.write_bytes(b"\xff\xfe")

    recovered = ConfigManager(path)
    assert recovered.get("workspaces") == {"Research": [{"box_title": "Papers"}]}
    recovered.save()
    assert ConfigManager(path).get("workspaces") == recovered.get("workspaces")
    assert json.loads(recovered.backup_path.read_text(encoding="utf-8"))["workspaces"] == {
        "Research": [{"box_title": "Papers"}],
    }


def test_missing_primary_recovers_backup(tmp_path) -> None:
    path = tmp_path / "config.json"
    manager = ConfigManager(path)
    manager.set("active_workspace", "Research")
    manager.save()
    manager.set("active_workspace", "Other")
    manager.save()
    path.unlink()
    assert ConfigManager(path).get("active_workspace") == "Research"


def test_defaults_are_isolated_and_reload_resets(tmp_path) -> None:
    first = ConfigManager(tmp_path / "first.json")
    second = ConfigManager(tmp_path / "second.json")
    first.get("windows").append({"box_title": "Local"})
    assert second.get("windows") == []
    assert first.load()["windows"] == []


def test_invalid_encoding_without_backup_uses_defaults(tmp_path) -> None:
    path = tmp_path / "config.json"
    path.write_bytes(b"\xff")
    assert ConfigManager(path).get("windows") == []


def test_unchanged_save_keeps_previous_distinct_backup(tmp_path, monkeypatch) -> None:
    from folderbox import config_manager

    path = tmp_path / "config.json"
    manager = ConfigManager(path)
    manager.set("active_workspace", "First")
    manager.save()
    manager.set("active_workspace", "Second")
    manager.save()

    def unexpected_write(*args):
        raise AssertionError("unchanged config should not be written")

    monkeypatch.setattr(config_manager, "atomic_write_text", unexpected_write)
    manager.save()
    assert json.loads(manager.backup_path.read_text(encoding="utf-8"))["active_workspace"] == "First"


def test_first_save_is_not_skipped(tmp_path) -> None:
    manager = ConfigManager(tmp_path / "config.json")
    manager.save()
    assert manager.config_path.exists()
    assert not manager.backup_path.exists()


def test_unchanged_memory_repairs_corrupt_primary(tmp_path) -> None:
    manager = ConfigManager(tmp_path / "config.json")
    manager.save()
    manager.config_path.write_text("broken", encoding="utf-8")
    manager.save()
    assert json.loads(manager.config_path.read_text(encoding="utf-8"))["windows"] == []

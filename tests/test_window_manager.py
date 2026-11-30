from folderbox.config_manager import ConfigManager
from folderbox.window_manager import WindowManager


class FakeSignal:
    def connect(self, callback) -> None:
        self.callback = callback


class FakeApp:
    def __init__(self) -> None:
        self.aboutToQuit = FakeSignal()


class FakeWindow:
    def __init__(self, state: dict) -> None:
        self.state = state

    def snapshot_state(self) -> dict:
        return dict(self.state)


def test_save_window_states_keeps_all_managed_boxes(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [
        FakeWindow({"folder": "A", "box_title": "One"}),
        FakeWindow({"folder": "B", "box_title": "Two"}),
    ]

    manager.save_window_states()

    assert config.get("windows") == [
        {"folder": "A", "box_title": "One"},
        {"folder": "B", "box_title": "Two"},
    ]


def test_save_workspace_sets_active_workspace(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [
        FakeWindow({"folder": "D:/Research", "box_title": "Papers", "locked": True})
    ]

    manager.save_workspace("Research")

    assert manager.active_workspace() == "Research"
    assert manager.workspace_names() == ["Research"]
    assert config.get("workspaces")["Research"][0]["box_title"] == "Papers"


def test_delete_workspace_does_not_delete_window_state(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": "D:/Research"})]
    manager.save_workspace("Research")

    assert manager.delete_workspace("Research")
    assert manager.workspace_names() == []
    assert config.get("windows") == [{"folder": "D:/Research"}]



def test_save_workspace_rejects_empty_layout(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)

    try:
        manager.save_workspace("Empty")
    except ValueError as exc:
        assert "at least one Box" in str(exc)
    else:
        raise AssertionError("Expected empty workspace save to fail")



def test_empty_window_state_does_not_erase_active_workspace(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": "D:/Research", "box_title": "Papers"})]
    manager.save_workspace("Research")

    manager.windows = []
    manager.save_window_states()

    assert config.get("windows") == []
    assert config.get("workspaces")["Research"] == [
        {"folder": "D:/Research", "box_title": "Papers"}
    ]



def test_rename_workspace_preserves_active_state(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": "D:/Research"})]
    manager.save_workspace("Research")

    assert manager.rename_workspace("Research", "Papers")
    assert manager.active_workspace() == "Papers"
    assert manager.workspace_names() == ["Papers"]
    assert manager.workspace_box_count("Papers") == 1


def test_rename_workspace_rejects_duplicate_name(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": "A"})]
    manager.save_workspace("One")
    manager.windows = [FakeWindow({"folder": "B"})]
    manager.save_workspace("Two")

    assert not manager.rename_workspace("One", "Two")
    assert manager.workspace_names() == ["One", "Two"]



def test_snap_preference_round_trip(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)

    assert manager.is_snap_enabled()
    manager.set_snap_enabled(False)

    assert not manager.is_snap_enabled()
    assert ConfigManager(tmp_path / "config.json").get("snap_enabled") is False


def test_cycle_workspace_wraps_names(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    config.set("workspaces", {"One": [{}], "Two": [{}]})
    config.set("active_workspace", "Two")

    loaded: list[str] = []
    manager.load_workspace = lambda name: loaded.append(name) or True

    assert manager.cycle_workspace(1)
    assert loaded == ["One"]



def test_normalized_workspace_preserves_edge_peek_preference(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)

    states = manager._normalize_window_states(
        [{"folder": "", "edge_peek_enabled": True}]
    )

    assert states[0]["edge_peek_enabled"] is True



def test_workspace_layout_policy_can_be_set_and_cleared(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": "D:/Research"})]
    manager.save_workspace("Research")

    assert manager.set_workspace_layout_mode("Research", "grid")
    assert manager.workspace_layout_mode("Research") == "grid"

    assert manager.set_workspace_layout_mode("Research", None)
    assert manager.workspace_layout_mode("Research") == ""


def test_workspace_layout_policy_rejects_unknown_modes(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": "D:/Research"})]
    manager.save_workspace("Research")

    assert not manager.set_workspace_layout_mode("Research", "spiral")
    assert manager.workspace_layout_mode("Research") == ""


def test_workspace_rename_moves_layout_policy(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": "D:/Research"})]
    manager.save_workspace("Research")
    manager.set_workspace_layout_mode("Research", "columns")

    assert manager.rename_workspace("Research", "Papers")
    assert manager.workspace_layout_mode("Research") == ""
    assert manager.workspace_layout_mode("Papers") == "columns"


def test_workspace_delete_removes_layout_policy(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": "D:/Research"})]
    manager.save_workspace("Research")
    manager.set_workspace_layout_mode("Research", "rows")

    assert manager.delete_workspace("Research")
    assert config.get("workspace_layouts") == {}


def test_workspace_load_applies_saved_layout_policy(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    config.set("workspaces", {"Research": [{"folder": ""}]})
    config.set("workspace_layouts", {"Research": "cascade"})

    created: list[dict] = []
    arranged: list[str] = []
    manager.create_window = lambda initial_state, offset_index, show: created.append(initial_state)
    manager.arrange_visible = lambda mode: arranged.append(mode) or 1

    assert manager.load_workspace("Research")
    assert created == [{"folder": "", "x": 200, "y": 200, "width": 420, "height": 520, "always_on_top": False, "background_opacity": 0.72, "view_mode": "icons", "box_title": "", "locked": False, "theme_mode": "light", "accent_color": "#3b82f6", "icon_size": 40, "edge_peek_enabled": False}]
    assert arranged == ["cascade"]



def test_workspace_hotkey_slot_can_be_set_and_cleared(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": "D:/Research"})]
    manager.save_workspace("Research")

    assert manager.set_workspace_hotkey_slot("Research", 1)
    assert manager.workspace_hotkey_slot("Research") == 1
    assert manager.workspace_hotkey_bindings() == {1: "Research"}

    assert manager.set_workspace_hotkey_slot("Research", None)
    assert manager.workspace_hotkey_slot("Research") == 0


def test_workspace_hotkey_slots_are_unique(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": "A"})]
    manager.save_workspace("One")
    manager.windows = [FakeWindow({"folder": "B"})]
    manager.save_workspace("Two")

    assert manager.set_workspace_hotkey_slot("One", 2)
    assert not manager.set_workspace_hotkey_slot("Two", 2)
    assert manager.workspace_hotkey_bindings() == {2: "One"}


def test_workspace_rename_moves_hotkey_binding(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": "D:/Research"})]
    manager.save_workspace("Research")
    manager.set_workspace_hotkey_slot("Research", 3)

    assert manager.rename_workspace("Research", "Papers")
    assert manager.workspace_hotkey_slot("Research") == 0
    assert manager.workspace_hotkey_slot("Papers") == 3


def test_workspace_delete_removes_hotkey_binding(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": "D:/Research"})]
    manager.save_workspace("Research")
    manager.set_workspace_hotkey_slot("Research", 4)

    assert manager.delete_workspace("Research")
    assert config.get("workspace_hotkeys") == {}


def test_workspace_hotkey_loads_bound_workspace(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    config.set("workspaces", {"Research": [{}]})
    config.set("workspace_hotkeys", {"Research": 5})

    loaded: list[str] = []
    manager.load_workspace = lambda name: loaded.append(name) or True

    assert manager.load_workspace_by_hotkey(5)
    assert loaded == ["Research"]



def test_workspace_export_and_import_preserve_layout_without_hotkey(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [
        FakeWindow({"folder": str(tmp_path), "box_title": "Papers"})
    ]
    manager.save_workspace("Research")
    manager.set_workspace_layout_mode("Research", "grid")
    manager.set_workspace_hotkey_slot("Research", 1)

    export_path = tmp_path / "Research.folderbox-workspace.json"
    manager.export_workspace("Research", export_path)

    imported_name = manager.import_workspace(export_path)

    assert imported_name == "Research (2)"
    assert manager.workspace_layout_mode(imported_name) == "grid"
    assert manager.workspace_hotkey_slot(imported_name) == 0
    assert manager.workspace_box_count(imported_name) == 1


def test_duplicate_workspace_preserves_layout_without_hotkey(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": str(tmp_path)})]
    manager.save_workspace("Research")
    manager.set_workspace_layout_mode("Research", "columns")
    manager.set_workspace_hotkey_slot("Research", 2)

    assert manager.duplicate_workspace("Research", "Research Copy")
    assert manager.workspace_box_count("Research Copy") == 1
    assert manager.workspace_layout_mode("Research Copy") == "columns"
    assert manager.workspace_hotkey_slot("Research Copy") == 0


def test_available_workspace_name_increments_suffix(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    config.set(
        "workspaces",
        {
            "Research": [{}],
            "Research (2)": [{}],
        },
    )

    assert manager.available_workspace_name("Research") == "Research (3)"
    assert manager.available_workspace_name("Study") == "Study"



def test_create_workspace_checkpoint_captures_active_live_state(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": "D:/Research", "x": 10})]
    manager.save_workspace("Research")
    manager.windows = [FakeWindow({"folder": "D:/Research", "x": 88})]
    manager.set_workspace_layout_mode("Research", "grid")

    checkpoint_id = manager.create_workspace_checkpoint("Research", "Stable")

    checkpoints = manager.workspace_checkpoints("Research")
    assert checkpoints[0]["id"] == checkpoint_id
    assert checkpoints[0]["label"] == "Stable"
    assert checkpoints[0]["windows"][0]["x"] == 88
    assert checkpoints[0]["layout_mode"] == "grid"


def test_restore_workspace_checkpoint_replaces_saved_state_and_layout(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": "", "x": 12})]
    manager.save_workspace("Research")
    manager.set_workspace_layout_mode("Research", "columns")
    checkpoint_id = manager.create_workspace_checkpoint("Research", "Stable")

    config.set("workspaces", {"Research": [{"folder": "", "x": 999}]})
    config.set("workspace_layouts", {"Research": "rows"})
    loaded: list[str] = []
    manager.load_workspace = lambda name: loaded.append(name) or True

    assert manager.restore_workspace_checkpoint("Research", checkpoint_id)
    assert config.get("workspaces")["Research"][0]["x"] == 12
    assert config.get("workspace_layouts")["Research"] == "columns"
    assert loaded == ["Research"]


def test_workspace_rename_moves_checkpoints(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": "D:/Research"})]
    manager.save_workspace("Research")
    manager.create_workspace_checkpoint("Research", "Stable")

    assert manager.rename_workspace("Research", "Papers")
    assert manager.workspace_checkpoints("Research") == []
    assert manager.workspace_checkpoints("Papers")[0]["label"] == "Stable"


def test_workspace_delete_removes_checkpoints(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": "D:/Research"})]
    manager.save_workspace("Research")
    manager.create_workspace_checkpoint("Research", "Stable")

    assert manager.delete_workspace("Research")
    assert config.get("workspace_checkpoints") == {}


def test_delete_workspace_checkpoint_removes_only_target(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": "D:/Research"})]
    manager.save_workspace("Research")
    first = manager.create_workspace_checkpoint("Research", "One")
    second = manager.create_workspace_checkpoint("Research", "Two")

    assert manager.delete_workspace_checkpoint("Research", first)
    checkpoints = manager.workspace_checkpoints("Research")
    assert [item["id"] for item in checkpoints] == [second]



def test_duplicate_workspace_does_not_copy_checkpoints(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": str(tmp_path)})]
    manager.save_workspace("Research")
    manager.create_workspace_checkpoint("Research", "Stable")

    assert manager.duplicate_workspace("Research", "Research Copy")
    assert manager.workspace_checkpoints("Research")
    assert manager.workspace_checkpoints("Research Copy") == []



def test_restore_creates_automatic_safety_checkpoint_with_current_state(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": "", "x": 12})]
    manager.save_workspace("Research")
    checkpoint_id = manager.create_workspace_checkpoint("Research", "Stable")

    manager.windows = [FakeWindow({"folder": "", "x": 777})]
    manager.load_workspace = lambda name: True

    assert manager.restore_workspace_checkpoint("Research", checkpoint_id)

    automatic = [
        item
        for item in manager.workspace_checkpoints("Research")
        if item["automatic"]
    ]
    assert len(automatic) == 1
    assert automatic[0]["windows"][0]["x"] == 777
    assert automatic[0]["label"].startswith("Before restore ")


def test_automatic_checkpoint_retention_preserves_manual_points(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)
    manager.windows = [FakeWindow({"folder": "", "x": 1})]
    manager.save_workspace("Research")
    manual_id = manager.create_workspace_checkpoint("Research", "Manual")

    for index in range(12):
        manager.windows = [FakeWindow({"folder": "", "x": index})]
        manager.create_workspace_checkpoint(
            "Research",
            f"Auto {index}",
            automatic=True,
        )

    checkpoints = manager.workspace_checkpoints("Research")
    automatic = [item for item in checkpoints if item["automatic"]]
    manual = [item for item in checkpoints if not item["automatic"]]

    assert len(automatic) == 10
    assert [item["label"] for item in automatic] == [f"Auto {i}" for i in range(2, 12)]
    assert [item["id"] for item in manual] == [manual_id]


def test_normalized_workspace_preserves_zero_and_negative_coordinates(tmp_path) -> None:
    manager = WindowManager(FakeApp(), ConfigManager(tmp_path / "config.json"))
    states = manager._normalize_window_states([{"x": 0, "y": 0}, {"x": -1280, "y": 0}])
    assert [(state["x"], state["y"]) for state in states] == [(0, 0), (-1280, 0)]


def test_display_recovery_persists_only_changed_layout(tmp_path) -> None:
    manager = WindowManager(FakeApp(), ConfigManager(tmp_path / "config.json"))
    saved = []
    recovered = []

    class DisplayWindow:
        def __init__(self, changed):
            self.changed = changed

        def recover_display_geometry(self):
            recovered.append(self.changed)
            return self.changed

    manager.save_window_states = lambda: saved.append(True)
    manager.windows = [DisplayWindow(False), DisplayWindow(True)]
    manager._recover_display_layout()
    assert recovered == [False, True]
    assert saved == [True]
    manager.windows = [DisplayWindow(False)]
    manager._recover_display_layout()
    assert saved == [True]


def test_normalizes_malformed_workspace_fields(tmp_path) -> None:
    manager = WindowManager(FakeApp(), ConfigManager(tmp_path / "config.json"))
    states = manager._normalize_window_states([
        {"x": "bad", "y": -600, "width": 10**30, "height": [],
         "background_opacity": "NaN", "icon_size": float("inf"), "locked": "false",
         "always_on_top": "true", "folder": {}, "box_title": "Keep",
         "theme_mode": "unknown", "view_mode": "other", "accent_color": "invalid"},
        {"x": 0, "y": "-42", "width": "640", "height": 720,
         "background_opacity": 1.5, "icon_size": 47, "locked": True},
    ])
    assert states[0] == {
        "folder": "", "x": 200, "y": -600, "width": 420, "height": 520,
        "always_on_top": False, "background_opacity": 0.72, "view_mode": "icons",
        "box_title": "Keep", "locked": False, "theme_mode": "light",
        "accent_color": "#3b82f6", "icon_size": 40, "edge_peek_enabled": False,
    }
    assert (states[1]["x"], states[1]["y"], states[1]["width"]) == (0, -42, 640)
    assert states[1]["background_opacity"] == 1.0
    assert states[1]["icon_size"] == 48
    assert states[1]["locked"] is True


def test_import_workspace_recovers_malformed_box_fields(tmp_path) -> None:
    import json

    manager = WindowManager(FakeApp(), ConfigManager(tmp_path / "config.json"))
    path = tmp_path / "invalid-fields.json"
    path.write_text(json.dumps({
        "format": "folderbox-workspace", "version": 1, "name": "Recovered",
        "windows": [{"x": [], "background_opacity": "Infinity", "box_title": "Keep"}],
    }), encoding="utf-8")
    assert manager.import_workspace(path) == "Recovered"
    state = manager.config.get("workspaces")["Recovered"][0]
    assert state["x"] == 200
    assert state["background_opacity"] == 0.72
    assert state["box_title"] == "Keep"


def test_busy_workspace_blocks_switch_restore_and_quit_without_mutation(tmp_path) -> None:
    config = ConfigManager(tmp_path / "config.json")
    manager = WindowManager(FakeApp(), config)

    class BusyWindow(FakeWindow):
        def has_pending_file_task(self):
            return True

    window = BusyWindow({"box_title": "Active"})
    manager.windows = [window]
    manager.save_workspace("Active")
    config.set("workspaces", {"Active": [{"box_title": "Active"}], "Other": [{"box_title": "Other"}]})
    checkpoint = manager.create_workspace_checkpoint("Active", "Stable")
    before = config.config_path.read_bytes()

    assert manager.has_pending_file_tasks()
    assert not manager.load_workspace("Other")
    assert not manager.restore_workspace_checkpoint("Active", checkpoint)
    assert not manager.quit()
    assert manager.windows == [window]
    assert manager.active_workspace() == "Active"
    assert config.config_path.read_bytes() == before

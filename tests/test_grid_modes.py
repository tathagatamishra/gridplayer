from gridplayer.models.grid_state import GridState
from gridplayer.models.playlist import Playlist
from gridplayer.params.static import GridMode
from gridplayer.utils.drop_zone import DropZone, zone_at
from gridplayer.utils.layout import FlowLayout, FlowMode


def test_single_axes_append_even_on_file_drop():
    flow = FlowLayout(FlowMode.SINGLE_ROW, size=2, ids=["a", "b"])
    flow.drop(["c"], None, None, DropZone.BEFORE, dst_id="a")
    assert flow.displayed_size() == (3, 1)
    assert flow.id_at(0, 2) == "c"
    flow.switch_mode(FlowMode.SINGLE_COLUMN)
    flow.add(["d"])
    assert flow.displayed_size() == (1, 4)
    assert flow.position_of("d") == (3, 0)
    assert zone_at(50, 99, 100, 100, GridMode.SINGLE_COLUMN) == DropZone.AFTER


def test_flexible_file_and_cell_moves():
    flow = FlowLayout(FlowMode.FLEXIBLE)
    flow.add(["a", "b"])
    flow.drop(["c"], None, None, DropZone.AFTER, dst_id="b")
    flow.drop(["d"], None, None, DropZone.BELOW, dst_id="a")
    flow.drop([], None, None, DropZone.BEFORE, src_id="c", dst_id="d")
    assert flow.flexible_rows() == [["a", "b"], ["c", "d"]]
    flow.drop([], None, None, DropZone.BELOW, src_id="a", dst_id="c")
    assert flow.flexible_rows() == [["b"], ["c", "d"], ["a"]]
    assert flow.id_at(0, 1) is None
    assert flow.position_of("a") == (2, 0)
    flow.drop([], None, None, DropZone.CENTER, src_id="a", dst_id="c")
    flow.remove("b")
    assert flow.flexible_rows() == [["a", "d"], ["c"]]
    flow.drop([], None, None, DropZone.ABOVE, src_id="d", dst_id="d")
    assert flow.flexible_rows() == [["d"], ["a"], ["c"]]
    assert zone_at(50, 1, 100, 100, GridMode.FLEXIBLE) == DropZone.ABOVE


def test_flexible_playlist_roundtrip():
    state = GridState(
        mode=GridMode.FLEXIBLE, video_order=["a", "b", "c"], row_lengths=[1, 2]
    )
    saved = Playlist(grid_state=state, videos=[]).dumps()
    restored = Playlist.parse(saved).grid_state
    assert restored.mode == GridMode.FLEXIBLE
    assert restored.row_lengths == [1, 2]
    assert restored.video_order == ["a", "b", "c"]

"""Fit mixed orientations, including additions, then restore each view."""

from gridplayer.params.static import VideoCellViewMode


def scenario(d):
    d.open(d.media.clips[0])
    a = d.wait_for_cell("a.mp4")
    a.view.set_cell_view_mode(VideoCellViewMode.STRETCH)
    d.act(a, "Preserve Video Ratio")
    d.open(d.media.shapes / "phone.mp4")
    b = d.wait_for_cell("phone.mp4")
    d.pump(0.4)
    for block in (a, b):
        frame = block.video_driver
        d.check("fit", frame.display_view.cell_view_mode == VideoCellViewMode.FIT)
        _, _, width, height = frame.view_placement().target
        w, h = (16, 9) if block is a else (9, 16)
        d.check("original aspect", abs(width / height - w / h) < 0.02)
    d.shot("mixed")
    d.act(a, "Preserve Video Ratio")
    d.check(
        "restore stretch",
        a.video_driver.display_view.cell_view_mode == VideoCellViewMode.STRETCH,
    )
    d.check(
        "restore other mode",
        b.video_driver.display_view.cell_view_mode == b.video_params.cell_view_mode,
    )

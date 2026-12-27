"""Play real clips while changing grid modes and moving cells."""

from gridplayer.utils.drop_zone import DropZone


def scenario(d):
    d.open(*d.media.clips)
    a, b, c = [d.wait_for_cell(path.name) for path in d.media.clips]
    d.act(a, "Single Row")
    d.check("horizontal", a.y() == b.y() == c.y() and a.x() < b.x() < c.x())
    d.act(a, "Single Column")
    d.check("vertical", a.x() == b.x() == c.x() and a.y() < b.y() < c.y())
    d.act(a, "Flexible")

    def move(src, dst, zone):
        d.ctx.commands.layout_drop([], src, dst, zone, False)
        d.pump()

    move(b, a, DropZone.AFTER)
    move(c, b, DropZone.AFTER)
    d.check("one row", a.y() == b.y() == c.y())
    d.open(d.media.feature)
    fourth = d.wait_for_cell("feature.mkv")
    move(fourth, c, DropZone.BELOW)
    move(c, fourth, DropZone.BEFORE)
    d.check("two pairs", a.y() == b.y() < c.y() == fourth.y() and c.x() < fourth.x())
    d.shot("pairs")
    move(a, fourth, DropZone.BELOW)
    d.check("three rows", b.y() < c.y() == fourth.y() < a.y())
    d.check("full width", a.width() == b.width() and a.width() > c.width())
    d.shot("three-rows")
    times = [v.time for v in (a, b, c, fourth)]
    d.wait_until(
        lambda: all(v.time != t for v, t in zip((a, b, c, fourth), times)),
        "all four playback clocks advance",
    )
    path = d.out / "flexible.gpls"
    d.player._managers_inst["playlist"]._make_playlist().save(path)
    d.ctx.commands.force_close_playlist()
    d.pump()
    d.open(path)
    a, b, c = [d.wait_for_cell(path.name) for path in d.media.clips]
    fourth = d.wait_for_cell("feature.mkv")
    d.check(
        "playlist restores rows",
        b.y() < c.y() == fourth.y() < a.y() and c.x() < fourth.x(),
    )

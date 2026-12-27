from __future__ import annotations

import math
import random
from enum import Enum, auto

from gridplayer.utils.drop_zone import DropZone, insert_index


class FlowMode(Enum):
    ROWS = auto()
    COLS = auto()
    SINGLE_ROW = auto()
    SINGLE_COLUMN = auto()
    FLEXIBLE = auto()


class FlowLayout:
    """Wrapping 1D order for Auto (Rows/Columns First). No holes."""

    def __init__(
        self,
        mode: FlowMode = FlowMode.ROWS,
        size: int = 0,
        is_fit: bool = False,
        ids: list[str] | None = None,
    ):
        self.mode = mode
        self.size = size
        self.is_fit = is_fit
        self.ids: list[str] = list(ids) if ids else []

        self.row_lengths: list[int] = []

    def flexible_rows(self) -> list[list[str]]:
        lengths = self.row_lengths
        if sum(lengths) != len(self.ids) or any(n <= 0 for n in lengths):
            return [self.ids.copy()] if self.ids else []
        result = []
        offset = 0
        for length in lengths:
            result.append(self.ids[offset : offset + length])
            offset += length
        return result

    def _set_rows(self, rows: list[list[str]]) -> None:
        self.ids = [item for row in rows for item in row]
        self.row_lengths = [len(row) for row in rows if row]

    def switch_mode(self, mode: FlowMode) -> None:
        if mode == self.mode:
            return
        if mode == FlowMode.FLEXIBLE:
            cols, rows = self.displayed_size()
            if self.mode in (FlowMode.COLS, FlowMode.SINGLE_COLUMN):
                self._set_rows(
                    [self.ids[i::rows] for i in range(min(rows, len(self.ids)))]
                )
            else:
                self._set_rows(
                    [self.ids[i : i + cols] for i in range(0, len(self.ids), cols)]
                )
        else:
            self.row_lengths = []
        self.mode = mode

    def displayed_size(self) -> tuple[int, int]:
        count = len(self.ids)
        if count <= 1:
            return 1, 1

        if self.mode == FlowMode.SINGLE_ROW:
            return count, 1
        if self.mode == FlowMode.SINGLE_COLUMN:
            return 1, count
        if self.mode == FlowMode.FLEXIBLE:
            rows = self.flexible_rows()
            return max(map(len, rows)), len(rows)

        grid_size = self.size
        if grid_size == 0:
            grid_size = math.ceil(math.sqrt(count))

        grid_slices = math.ceil(count / grid_size)
        if self.mode != FlowMode.COLS:
            return grid_size, grid_slices
        return grid_slices, grid_size

    def id_at(self, row: int, col: int) -> str | None:
        cols, rows = self.displayed_size()
        if not (0 <= row < rows and 0 <= col < cols):
            return None
        if self.mode == FlowMode.FLEXIBLE:
            lines = self.flexible_rows()
            if row < len(lines) and col < len(lines[row]):
                return lines[row][col]
            return None
        if self.mode == FlowMode.COLS:
            idx = col * rows + row
        else:
            idx = row * cols + col
        if idx >= len(self.ids):
            return None
        return self.ids[idx]

    def position_of(self, video_id: str) -> tuple[int, int] | None:
        if video_id not in self.ids:
            return None
        if self.mode == FlowMode.FLEXIBLE:
            for r, line in enumerate(self.flexible_rows()):
                if video_id in line:
                    return r, line.index(video_id)
        idx = self.ids.index(video_id)
        cols, rows = self.displayed_size()
        if self.mode == FlowMode.COLS:
            col, row = divmod(idx, rows)
        else:
            row, col = divmod(idx, cols)
        return row, col

    def order(self) -> list[str]:
        return list(self.ids)

    def contains(self, video_id: str) -> bool:
        return video_id in self.ids

    def add(self, video_ids: list[str]) -> list[str]:
        if self.mode == FlowMode.FLEXIBLE and video_ids:
            rows = self.flexible_rows() or [[]]
            incoming = set(video_ids)
            rows = [[v for v in row if v not in incoming] for row in rows]
            rows[-1].extend(dict.fromkeys(video_ids))
            self._set_rows(rows)
            return []
        for video_id in video_ids:
            if video_id in self.ids:
                self.ids.remove(video_id)
            self.ids.append(video_id)
        return []

    def remove(self, video_id: str) -> None:
        if self.mode == FlowMode.FLEXIBLE:
            self._set_rows(
                [[i for i in row if i != video_id] for row in self.flexible_rows()]
            )
            return
        self.ids = [i for i in self.ids if i != video_id]

    def free_capacity(self) -> int | None:
        return None

    def shuffle(self) -> None:
        if len(self.ids) <= 1:
            return
        original = self.ids[:]
        random.shuffle(self.ids)
        if self.ids == original:
            random.shuffle(self.ids)

    def replace_id(self, old_id: str, new_id: str) -> None:
        self.ids = [new_id if i == old_id else i for i in self.ids]

    def drop(
        self,
        video_ids: list[str],
        row: int | None,
        col: int | None,
        zone: DropZone | None,
        *,
        is_replace: bool = False,
        src_id: str | None = None,
        dst_id: str | None = None,
    ) -> list[str]:
        if self.mode == FlowMode.FLEXIBLE:
            return self._drop_flexible(video_ids, src_id, dst_id, zone, is_replace)
        if (
            not src_id
            and not is_replace
            and self.mode in (FlowMode.SINGLE_ROW, FlowMode.SINGLE_COLUMN)
        ):
            return self.add(video_ids)
        if src_id:
            return self._drop_internal(src_id, dst_id, zone, is_replace)

        if not video_ids:
            return []

        if dst_id is None or zone is None:
            return self.add(video_ids)

        if dst_id not in self.ids:
            return self.add(video_ids)

        if is_replace:
            self.replace_id(dst_id, video_ids[0])
            rest = video_ids[1:]
            if not rest:
                return []
            at = self.ids.index(video_ids[0]) + 1
            return self._insert_ids(rest, at)

        at = insert_index(self.ids.index(dst_id), zone)
        return self._insert_ids(video_ids, at)

    def _drop_flexible(self, video_ids, src_id, dst_id, zone, is_replace):
        if dst_id not in self.ids or zone is None:
            return [] if src_id else self.add(video_ids)
        rows = self.flexible_rows()
        target = next(i for i, line in enumerate(rows) if dst_id in line)
        line = rows[target]
        if src_id:
            if src_id not in self.ids or (
                src_id == dst_id
                and (is_replace or zone not in (DropZone.ABOVE, DropZone.BELOW))
            ):
                return []
            if zone == DropZone.CENTER and not is_replace:
                return self._drop_internal(src_id, dst_id, zone, False)
            # Keep empty source rows until after insertion so target indices stay valid.
            next(row for row in rows if src_id in row).remove(src_id)
            video_ids = [src_id]
        if is_replace:
            index = line.index(dst_id)
            line[index : index + 1] = video_ids
        elif zone in (DropZone.ABOVE, DropZone.BELOW):
            rows.insert(target + int(zone == DropZone.BELOW), video_ids)
        else:
            index = insert_index(line.index(dst_id), zone)
            line[index:index] = video_ids
        self._set_rows(rows)
        return []

    def _drop_internal(
        self,
        src_id: str,
        dst_id: str | None,
        zone: DropZone | None,
        is_replace: bool,
    ) -> list[str]:
        if dst_id is None or src_id not in self.ids:
            return []
        if src_id == dst_id:
            return []
        if dst_id not in self.ids:
            return []

        if is_replace:
            src_idx = self.ids.index(src_id)
            dst_idx = self.ids.index(dst_id)
            self.ids.pop(src_idx)
            if src_idx < dst_idx:
                dst_idx -= 1
            self.ids[dst_idx] = src_id
            return []

        if zone == DropZone.CENTER or zone is None:
            si, di = self.ids.index(src_id), self.ids.index(dst_id)
            self.ids[si], self.ids[di] = self.ids[di], self.ids[si]
            return []

        self.ids.remove(src_id)
        at = insert_index(self.ids.index(dst_id), zone)
        self.ids.insert(at, src_id)
        return []

    def _insert_ids(self, video_ids: list[str], at: int) -> list[str]:
        for video_id in video_ids:
            if video_id in self.ids:
                old = self.ids.index(video_id)
                self.ids.pop(old)
                if old < at:
                    at -= 1
        at = max(0, min(at, len(self.ids)))
        self.ids[at:at] = video_ids
        return []

"""ノートレーンレンダラー: リズムゲームのノート表示."""

import cv2
import numpy as np

from dorum_freak.config.drum_layout import DrumLayout
from dorum_freak.game.note_chart import Note, NoteChart
from dorum_freak.game.scoring import (
    JUDGMENT_COLORS,
    TimingJudgment,
)

# Lane configuration
LANE_AREA_RATIO = 0.35  # Right 35% of screen for note lanes
JUDGMENT_LINE_Y_RATIO = 0.85  # Judgment line at 85% from top
SCROLL_WINDOW = 2.0  # Show notes 2 seconds ahead
NOTE_HEIGHT = 12  # Note rectangle height in pixels
LANE_PADDING = 5  # Padding between lanes

# Pad names that get lanes (in order from left to right)
LANE_PADS = [
    "hihat_closed",
    "snare",
    "tom_high",
    "tom_mid",
    "tom_low",
    "kick",
    "crash",
    "ride",
]


class NoteRenderer:
    """ノートレーンを描画するレンダラー.

    画面右側にドラムパッドに対応するレーンを表示し、
    ノートが上から下にスクロールして判定ラインに到達する
    ドラムマニア風の表示を行う。
    """

    def __init__(
        self, layout: DrumLayout, screen_width: int, screen_height: int
    ) -> None:
        """レンダラーを初期化する.

        Args:
            layout: ドラムセットの配置情報
            screen_width: 画面幅
            screen_height: 画面高さ
        """
        self._layout = layout
        self._screen_width = screen_width
        self._screen_height = screen_height

        # Calculate lane area
        self._lane_start_x = int(screen_width * (1 - LANE_AREA_RATIO))
        self._lane_width = screen_width - self._lane_start_x
        self._judgment_y = int(screen_height * JUDGMENT_LINE_Y_RATIO)

        # Build pad -> color map from layout
        self._pad_colors: dict[str, tuple[int, int, int]] = {}
        for pad in layout.pads:
            self._pad_colors[pad.sound_name] = pad.color

        # Build lane positions
        self._lane_positions: dict[str, int] = {}
        active_lanes = [p for p in LANE_PADS if p in self._pad_colors]
        if active_lanes:
            lane_unit = self._lane_width // (len(active_lanes) + 1)
            for i, pad_name in enumerate(active_lanes):
                self._lane_positions[pad_name] = self._lane_start_x + lane_unit * (
                    i + 1
                )

    def render(
        self,
        frame: np.ndarray,
        chart: NoteChart,
        current_time: float,
        last_judgment: TimingJudgment | None = None,
        last_judgment_time: float = 0.0,
    ) -> np.ndarray:
        """ノートレーンを描画する.

        Args:
            frame: 描画対象のフレーム
            chart: 現在のノートチャート
            current_time: 現在の再生時刻（秒）
            last_judgment: 最後の判定結果
            last_judgment_time: 最後の判定時刻

        Returns:
            描画後のフレーム
        """
        # Draw semi-transparent lane background
        overlay = frame.copy()
        cv2.rectangle(
            overlay,
            (self._lane_start_x, 0),
            (self._screen_width, self._screen_height),
            (20, 20, 20),
            -1,
        )
        frame = cv2.addWeighted(overlay, 0.7, frame, 0.3, 0)

        # Draw lane lines
        for pad_name, x in self._lane_positions.items():
            color = self._pad_colors.get(pad_name, (100, 100, 100))
            # Dim lane line
            cv2.line(frame, (x, 0), (x, self._screen_height), (40, 40, 40), 1)
            # Lane label at bottom
            cv2.putText(
                frame,
                pad_name[:4],
                (x - 15, self._screen_height - 5),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.3,
                color,
                1,
            )

        # Draw judgment line
        cv2.line(
            frame,
            (self._lane_start_x, self._judgment_y),
            (self._screen_width, self._judgment_y),
            (255, 255, 255),
            2,
        )

        # Draw notes
        visible_notes = chart.notes_in_window(
            current_time, before=0.5, after=SCROLL_WINDOW
        )
        for note in visible_notes:
            self._draw_note(frame, note, current_time)

        # Draw judgment feedback
        if last_judgment is not None and (current_time - last_judgment_time) < 0.5:
            self._draw_judgment(frame, last_judgment, current_time - last_judgment_time)

        return frame

    def _draw_note(self, frame: np.ndarray, note: Note, current_time: float) -> None:
        """個別のノートを描画する.

        Args:
            frame: 描画対象のフレーム
            note: 描画するノート
            current_time: 現在の時刻
        """
        x = self._lane_positions.get(note.pad_name)
        if x is None:
            return

        # Calculate Y position based on time difference
        time_diff = note.time - current_time
        # Map time to Y: judgment line at time_diff=0, top at time_diff=SCROLL_WINDOW
        y_ratio = 1.0 - (time_diff / SCROLL_WINDOW)
        y = int(y_ratio * self._judgment_y)

        if y < -NOTE_HEIGHT or y > self._screen_height:
            return

        color = self._pad_colors.get(note.pad_name, (200, 200, 200))

        if note.hit:
            # Dimmed for hit notes
            dim_color = tuple(c // 3 for c in color)
            cv2.rectangle(
                frame,
                (x - 12, y - NOTE_HEIGHT // 2),
                (x + 12, y + NOTE_HEIGHT // 2),
                dim_color,
                1,
            )
        else:
            # Bright for active notes
            cv2.rectangle(
                frame,
                (x - 12, y - NOTE_HEIGHT // 2),
                (x + 12, y + NOTE_HEIGHT // 2),
                color,
                -1,
            )
            cv2.rectangle(
                frame,
                (x - 12, y - NOTE_HEIGHT // 2),
                (x + 12, y + NOTE_HEIGHT // 2),
                (255, 255, 255),
                1,
            )

    def _draw_judgment(
        self, frame: np.ndarray, judgment: TimingJudgment, elapsed: float
    ) -> None:
        """判定フィードバックを描画する.

        Args:
            frame: 描画対象のフレーム
            judgment: 判定結果
            elapsed: 判定からの経過時間（秒）
        """
        color = JUDGMENT_COLORS.get(judgment, (255, 255, 255))
        alpha = max(0.0, 1.0 - elapsed * 2)  # Fade out over 0.5s

        text = judgment.value
        text_size = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 1.0, 2)[0]
        center_x = self._lane_start_x + self._lane_width // 2
        text_x = center_x - text_size[0] // 2
        text_y = self._judgment_y - 30

        # Draw with alpha effect using thickness
        thickness = max(1, int(2 * alpha))
        adjusted_color = tuple(int(c * alpha) for c in color)
        cv2.putText(
            frame,
            text,
            (text_x, text_y),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.0,
            adjusted_color,
            thickness,
        )

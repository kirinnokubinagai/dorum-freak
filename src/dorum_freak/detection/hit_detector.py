"""ヒット検出モジュール: ストライク動作（下向きの速い動き）を検出してヒット判定する."""

import time
from dataclasses import dataclass

from dorum_freak.config.drum_layout import DrumLayout, DrumPad
from dorum_freak.detection.detector import Detection


@dataclass
class HitEvent:
    """ヒットイベントを表すデータクラス.

    Attributes:
        pad: ヒットされたドラムパッド
        detection: ヒットを引き起こした検出結果
        timestamp: ヒット発生時刻（Unix時間）
        velocity: MIDIベロシティ値（40-127）
    """

    pad: DrumPad
    detection: Detection
    timestamp: float
    velocity: int  # 40-127


class HitDetector:
    """ストライク動作を検出してドラムヒットを判定する.

    スティック先端と足首の検出を使い分け、入力タイプに応じた
    パッドへのヒット判定を行う。ハイハットペダル状態の追跡と
    ダブルキックモードもサポートする。
    """

    COOLDOWN_SECONDS = 0.20
    MIN_STRIKE_SPEED_Y = 8.0
    MIN_FOOT_STRIKE_SPEED_Y = 5.0
    MAX_STRIKE_SPEED_Y = 60.0
    POSITION_HISTORY_SIZE = 3
    MIN_VELOCITY = 40
    MAX_VELOCITY = 127
    MIN_RECOIL_Y = 15.0

    HAND_LABELS = {"left_stick", "right_stick"}
    FOOT_LABELS = {"left_ankle", "right_ankle"}
    HIHAT_PEDAL_LABEL = "left_ankle"

    def __init__(self, layout: DrumLayout) -> None:
        """ドラムレイアウトで初期化する.

        Args:
            layout: ドラムパッドの配置情報
        """
        self._layout = layout
        self._last_hit_times: dict[str, float] = {}
        self._position_history: dict[str, list[tuple[int, int]]] = {}
        self._was_in_pad: dict[tuple[str, str], bool] = {}
        self._needs_recoil: dict[tuple[str, str], bool] = {}
        self._hihat_open: bool = False
        self._hihat_pedal_threshold_y: float | None = None
        self._double_kick: bool = False
        self._kick_labels: set[str] = {"right_ankle"}

    @property
    def hihat_open(self) -> bool:
        """ハイハットのオープン状態を返す."""
        return self._hihat_open

    @property
    def double_kick(self) -> bool:
        """ダブルキックモードの状態を返す."""
        return self._double_kick

    def toggle_double_kick(self) -> None:
        """ダブルキックモードを切り替える."""
        self._double_kick = not self._double_kick
        if self._double_kick:
            self._kick_labels = {"left_ankle", "right_ankle"}
            self._hihat_open = False
        else:
            self._kick_labels = {"right_ankle"}

    def update_hihat_state(self, detections: list[Detection]) -> None:
        """左足首のY位置でハイハット開閉を判定する.

        Args:
            detections: 検出結果リスト
        """
        if self._double_kick:
            self._hihat_open = False
            return

        for det in detections:
            if det.label != self.HIHAT_PEDAL_LABEL:
                continue
            if self._hihat_pedal_threshold_y is None:
                self._hihat_pedal_threshold_y = float(det.center[1])
                return
            self._hihat_open = det.center[1] < self._hihat_pedal_threshold_y - 15

    def detect_hits(
        self, detections: list[Detection], current_time: float | None = None
    ) -> list[HitEvent]:
        """検出結果からストライク動作を判定してヒットイベントを返す.

        入力タイプ（hand/foot）に応じてパッドとのマッチングを行い、
        リコイル要求によって連続誤打を防ぐ。

        Args:
            detections: フレームからの検出結果リスト
            current_time: 現在時刻（Noneの場合はtime.time()を使用）

        Returns:
            このフレームで発生したヒットイベントのリスト
        """
        if current_time is None:
            current_time = time.time()

        hits = []
        for detection in detections:
            history = self._position_history.setdefault(detection.label, [])
            history.append(detection.center)
            if len(history) > self.POSITION_HISTORY_SIZE:
                history.pop(0)

            downward_speed = self._calc_downward_speed(history)
            min_speed = self._get_min_speed(detection.label)

            for pad in self._layout.pads:
                if not self._is_valid_input(detection.label, pad):
                    continue

                key = (detection.label, pad.name)

                if not self._is_collision(detection.center, pad):
                    self._was_in_pad[key] = False
                    self._needs_recoil[key] = False
                    continue

                if self._is_on_cooldown(pad.name, current_time):
                    self._was_in_pad[key] = True
                    continue

                # リコイルチェック
                if self._needs_recoil.get(key, False):
                    upward_speed = self._calc_upward_speed(history)
                    if upward_speed >= self.MIN_RECOIL_Y:
                        self._needs_recoil[key] = False
                    continue

                if downward_speed < min_speed:
                    self._was_in_pad[key] = True
                    continue

                velocity = self._speed_to_velocity(downward_speed)
                hits.append(
                    HitEvent(
                        pad=pad,
                        detection=detection,
                        timestamp=current_time,
                        velocity=velocity,
                    )
                )
                self._last_hit_times[pad.name] = current_time
                self._was_in_pad[key] = True
                self._needs_recoil[key] = True

        return hits

    def _is_valid_input(self, label: str, pad: DrumPad) -> bool:
        """検出ラベルがパッドの入力タイプに合致するか判定する.

        footタイプのパッドは足首検出を優先するが、
        スティックでも叩けるようフォールバックする。
        """
        if pad.input_type == "hand":
            return label in self.HAND_LABELS
        if pad.input_type == "foot":
            return label in self._kick_labels or label in self.HAND_LABELS
        return False

    def _get_min_speed(self, label: str) -> float:
        """検出ラベルに応じた最小速度閾値を返す."""
        if label in self.FOOT_LABELS:
            return self.MIN_FOOT_STRIKE_SPEED_Y
        return self.MIN_STRIKE_SPEED_Y

    def _calc_downward_speed(self, history: list[tuple[int, int]]) -> float:
        """位置履歴からY方向の下向き速度を計算する.

        Args:
            history: 位置履歴（最新がリスト末尾）

        Returns:
            下向き速度（px/frame）。上向きまたは不足データの場合は0.0
        """
        if len(history) < 2:
            return 0.0

        prev = history[-2]
        curr = history[-1]
        dy = curr[1] - prev[1]

        if dy <= 0:
            return 0.0
        return float(dy)

    def _calc_upward_speed(self, history: list[tuple[int, int]]) -> float:
        """位置履歴からY方向の上向き移動量を計算する.

        Args:
            history: 位置履歴（最新がリスト末尾）

        Returns:
            上向き移動量（px/frame）。下向きまたは不足データの場合は0.0
        """
        if len(history) < 2:
            return 0.0

        prev = history[-2]
        curr = history[-1]
        dy = prev[1] - curr[1]

        if dy <= 0:
            return 0.0
        return float(dy)

    def _speed_to_velocity(self, downward_speed: float) -> int:
        """下向き速度をMIDIベロシティ(40-127)にマッピングする."""
        speed_range = self.MAX_STRIKE_SPEED_Y - self.MIN_STRIKE_SPEED_Y
        normalized = (downward_speed - self.MIN_STRIKE_SPEED_Y) / speed_range
        normalized = max(0.0, min(1.0, normalized))
        velocity_range = self.MAX_VELOCITY - self.MIN_VELOCITY
        return int(self.MIN_VELOCITY + normalized * velocity_range)

    def _is_collision(self, point: tuple[int, int], pad: DrumPad) -> bool:
        """点がパッドの円形領域内にあるかを判定する."""
        dx = point[0] - pad.x
        dy = point[1] - pad.y
        return (dx * dx + dy * dy) <= (pad.radius * pad.radius)

    def _is_on_cooldown(self, pad_name: str, current_time: float) -> bool:
        """パッドがまだクールダウン中かを確認する."""
        last_hit = self._last_hit_times.get(pad_name, 0.0)
        return (current_time - last_hit) < self.COOLDOWN_SECONDS

    def reset(self) -> None:
        """全状態をリセットする."""
        self._last_hit_times.clear()
        self._position_history.clear()
        self._was_in_pad.clear()
        self._needs_recoil.clear()
        self._hihat_pedal_threshold_y = None

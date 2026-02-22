"""フリープレイモード: 自由にドラムを演奏するモード."""

from __future__ import annotations

from typing import TYPE_CHECKING

import cv2
import numpy as np

if TYPE_CHECKING:
    from dorum_freak.audio.player import DrumSoundPlayer
    from dorum_freak.recording.recorder import DrumRecorder

from dorum_freak.detection.hit_detector import HitEvent


class FreePlayMode:
    """フリープレイモード: カメラ検出→ドラム音再生→録音.

    ヒットイベントに応じて即座に音を再生し、
    オプションでMIDIに録音する。
    """

    def __init__(
        self,
        player: DrumSoundPlayer,
        recorder: DrumRecorder,
    ) -> None:
        """フリープレイモードを初期化する.

        Args:
            player: ドラム音再生プレーヤー
            recorder: 演奏録音レコーダー
        """
        self._player = player
        self._recorder = recorder
        self._is_recording = False
        self._recent_hits: list[tuple[str, float]] = []  # (pad_name, timestamp)

    def on_enter(self) -> None:
        """モード開始."""
        self._recent_hits.clear()

    def on_exit(self) -> None:
        """モード終了."""
        if self._is_recording:
            self.toggle_recording()

    def update(self, hits: list[HitEvent], current_time: float) -> None:
        """ヒットイベントを処理して音を再生する.

        Args:
            hits: 検出されたヒットイベント
            current_time: 現在の時刻
        """
        for hit in hits:
            self._player.play(hit.pad.sound_name, hit.velocity)
            self._recent_hits.append((hit.pad.name, current_time))

            if self._is_recording:
                self._recorder.record_hit(hit.pad.sound_name, hit.velocity)

        # Keep only recent hits for display (last 2 seconds)
        self._recent_hits = [
            (name, t) for name, t in self._recent_hits if current_time - t < 2.0
        ]

    def render(self, frame: np.ndarray) -> np.ndarray:
        """フリープレイモードのUI描画.

        Args:
            frame: 描画対象のフレーム

        Returns:
            描画後のフレーム
        """
        # Mode label
        cv2.putText(
            frame,
            "FREE PLAY",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (0, 255, 0),
            2,
        )

        # Recording indicator
        if self._is_recording:
            cv2.circle(frame, (frame.shape[1] - 30, 30), 10, (0, 0, 255), -1)
            cv2.putText(
                frame,
                "REC",
                (frame.shape[1] - 70, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (0, 0, 255),
                2,
            )

        # Recent hits display
        y_offset = 60
        for pad_name, _ in self._recent_hits[-5:]:
            cv2.putText(
                frame,
                pad_name,
                (10, y_offset),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                (255, 255, 0),
                1,
            )
            y_offset += 20

        return frame

    def toggle_recording(self) -> None:
        """録音のオン/オフを切り替える."""
        if self._is_recording:
            self._recorder.stop()
            self._is_recording = False
        else:
            self._recorder.start()
            self._is_recording = True

    @property
    def is_recording(self) -> bool:
        """録音中かどうかを返す."""
        return self._is_recording

    def get_state(self) -> dict:
        """JSON直列化可能なモード状態を返す."""
        return {
            "mode": "free_play",
            "is_recording": self._is_recording,
            "recent_hits": [name for name, _ in self._recent_hits[-5:]],
        }

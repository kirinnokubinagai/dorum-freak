"""メトロノームモジュール: BPM設定可能なクリック音再生."""

from __future__ import annotations

import time
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from dorum_freak.audio.player import DrumSoundPlayer


class Metronome:
    """BPM設定可能なメトロノーム.

    ダウンビートとアップビートで異なるクリック音を再生し、
    ビート位置をトラッキングする。
    """

    def __init__(
        self,
        player: DrumSoundPlayer,
        bpm: int = 120,
        time_signature: int = 4,
    ) -> None:
        """メトロノームを初期化する.

        Args:
            player: オーディオプレーヤー
            bpm: テンポ（beats per minute）
            time_signature: 拍子（1小節あたりのビート数）
        """
        self._player = player
        self._bpm = bpm
        self._time_signature = time_signature
        self._running = False
        self._beat_count = 0
        self._last_beat_time = 0.0

    @property
    def bpm(self) -> int:
        """現在のBPMを返す."""
        return self._bpm

    @property
    def beat_count(self) -> int:
        """現在のビート番号（0-indexed）を返す."""
        return self._beat_count

    @property
    def time_signature(self) -> int:
        """拍子を返す."""
        return self._time_signature

    @property
    def is_downbeat(self) -> bool:
        """現在がダウンビートかどうかを返す."""
        return self._beat_count % self._time_signature == 0

    @property
    def is_running(self) -> bool:
        """メトロノームが動作中かどうかを返す."""
        return self._running

    def set_bpm(self, bpm: int) -> None:
        """BPMを設定する.

        Args:
            bpm: 新しいBPM値（30-300の範囲にクランプ）
        """
        self._bpm = max(30, min(300, bpm))

    def start(self) -> None:
        """メトロノームを開始する."""
        self._running = True
        self._beat_count = 0
        self._last_beat_time = 0.0

    def stop(self) -> None:
        """メトロノームを停止する."""
        self._running = False
        self._beat_count = 0

    def toggle(self) -> None:
        """メトロノームの開始/停止を切り替える."""
        if self._running:
            self.stop()
        else:
            self.start()

    def update(self, current_time: float) -> None:
        """毎フレーム呼び出してビートを更新する.

        Args:
            current_time: 現在時刻（Unix時間）
        """
        if not self._running:
            return

        beat_interval = 60.0 / self._bpm

        if self._last_beat_time == 0.0:
            self._last_beat_time = current_time
            self._play_click()
            return

        elapsed = current_time - self._last_beat_time
        if elapsed >= beat_interval:
            self._beat_count += 1
            self._last_beat_time += beat_interval
            # 大きなラグがあった場合はリセット
            if current_time - self._last_beat_time > beat_interval:
                self._last_beat_time = current_time
            self._play_click()

    def _play_click(self) -> None:
        """現在のビート位置に応じたクリック音を再生する."""
        if self.is_downbeat:
            self._player.play("metronome_down", velocity=100)
        else:
            self._player.play("metronome_up", velocity=80)

    def get_state(self) -> dict:
        """JSON直列化可能な状態を返す."""
        return {
            "running": self._running,
            "bpm": self._bpm,
            "beat": self._beat_count % self._time_signature,
            "time_signature": self._time_signature,
            "is_downbeat": self.is_downbeat,
        }

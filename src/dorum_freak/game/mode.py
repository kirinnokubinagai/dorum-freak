"""ゲームモード定義モジュール."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

import numpy as np

if TYPE_CHECKING:
    from dorum_freak.detection.hit_detector import HitEvent


class GameMode(Protocol):
    """ゲームモードのプロトコル定義.

    各ゲームモード（フリープレイ、リズムゲーム等）が実装すべきインターフェース。
    """

    def on_enter(self) -> None:
        """モード開始時の初期化処理."""
        ...

    def on_exit(self) -> None:
        """モード終了時のクリーンアップ処理."""
        ...

    def update(self, hits: list[HitEvent], current_time: float) -> None:
        """フレームごとの更新処理.

        Args:
            hits: 現在のフレームで検出されたヒットイベント
            current_time: 現在の時刻
        """
        ...

    def render(self, frame: np.ndarray) -> np.ndarray:
        """フレーム上にモード固有の描画を行う.

        Args:
            frame: カメラからのフレーム画像

        Returns:
            描画後のフレーム
        """
        ...

    def get_state(self) -> dict:
        """JSON直列化可能なモード状態を返す.

        Returns:
            モード固有の状態辞書
        """
        ...

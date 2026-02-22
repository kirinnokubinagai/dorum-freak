"""AR描画モジュール: カメラ映像上にドラムセットを描画する."""

import cv2
import numpy as np

from dorum_freak.config.drum_layout import DrumLayout, DrumPad


class ARRenderer:
    """カメラ映像上に仮想ドラムセットを描画する."""

    def __init__(self, layout: DrumLayout) -> None:
        """レンダラーを初期化する.

        Args:
            layout: ドラムセットの配置設定
        """
        self._layout = layout

    def render_drum_pads(self, frame: np.ndarray) -> np.ndarray:
        """フレーム上にドラムパッドを描画する.

        Args:
            frame: カメラからのフレーム画像

        Returns:
            ドラムパッドが描画されたフレーム
        """
        overlay = frame.copy()

        for pad in self._layout.pads:
            self._draw_pad(overlay, pad)

        return cv2.addWeighted(overlay, 0.6, frame, 0.4, 0)

    def _draw_pad(self, frame: np.ndarray, pad: DrumPad) -> None:
        """個別のドラムパッドを描画する.

        Args:
            frame: 描画対象のフレーム
            pad: ドラムパッド情報
        """
        cv2.circle(
            frame,
            (pad.x, pad.y),
            pad.radius,
            pad.color,
            -1,
        )
        # Border ring for better visibility
        cv2.circle(frame, (pad.x, pad.y), pad.radius, (255, 255, 255), 1)

        # Center text using getTextSize
        font = cv2.FONT_HERSHEY_SIMPLEX
        font_scale = 0.5
        thickness = 1
        (text_w, text_h), _ = cv2.getTextSize(pad.name, font, font_scale, thickness)
        text_x = pad.x - text_w // 2
        text_y = pad.y + text_h // 2
        cv2.putText(
            frame,
            pad.name,
            (text_x, text_y),
            font,
            font_scale,
            (255, 255, 255),
            thickness,
        )

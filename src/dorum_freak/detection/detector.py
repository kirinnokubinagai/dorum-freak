"""YOLO検出モジュール: ドラムスティックと足の位置・動きを検出する."""

from dataclasses import dataclass

import numpy as np


@dataclass
class Detection:
    """検出結果を表すデータクラス."""

    label: str
    confidence: float
    bbox: tuple[int, int, int, int]
    center: tuple[int, int]


class DrumStickDetector:
    """YOLOv8を使用してドラムスティックと足を検出する."""

    def __init__(self, model_path: str | None = None) -> None:
        """検出器を初期化する.

        Args:
            model_path: YOLOモデルのパス。Noneの場合はデフォルトモデルを使用
        """
        self._model_path = model_path
        self._model = None

    def load_model(self) -> None:
        """YOLOモデルをロードする."""
        from ultralytics import YOLO

        if self._model_path:
            self._model = YOLO(self._model_path)
        else:
            self._model = YOLO("yolov8n.pt")

    def detect(self, frame: np.ndarray) -> list[Detection]:
        """フレームからドラムスティックと足を検出する.

        Args:
            frame: カメラからのフレーム画像（BGR形式）

        Returns:
            検出結果のリスト
        """
        if self._model is None:
            self.load_model()

        results = self._model(frame, verbose=False)
        detections: list[Detection] = []

        for result in results:
            for box in result.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                center_x = (x1 + x2) // 2
                center_y = (y1 + y2) // 2

                detections.append(
                    Detection(
                        label=result.names[int(box.cls[0])],
                        confidence=float(box.conf[0]),
                        bbox=(x1, y1, x2, y2),
                        center=(center_x, center_y),
                    )
                )

        return detections

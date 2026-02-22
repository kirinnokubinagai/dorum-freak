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


class PoseStickDetector:
    """YOLOv8ポーズ推定でスティック先端と足首位置を検出する.

    肘→手首ベクトルを延長してスティック先端位置を推定する。
    足首キーポイントも抽出してキック・ハイハットペダル操作に使用する。
    """

    LEFT_ELBOW_IDX = 7
    RIGHT_ELBOW_IDX = 8
    LEFT_WRIST_IDX = 9
    RIGHT_WRIST_IDX = 10
    LEFT_ANKLE_IDX = 15
    RIGHT_ANKLE_IDX = 16
    MIN_CONFIDENCE = 0.5
    STICK_EXTENSION_FACTOR = 0.7

    def __init__(self, model_path: str | None = None) -> None:
        """ポーズ検出器を初期化する.

        Args:
            model_path: YOLOポーズモデルのパス。Noneの場合はyolov8n-pose.ptを使用
        """
        self._model_path = model_path
        self._model = None

    def load_model(self) -> None:
        """YOLOポーズモデルをロードする."""
        from ultralytics import YOLO

        if self._model_path:
            self._model = YOLO(self._model_path)
        else:
            self._model = YOLO("yolov8n-pose.pt")

    def detect(self, frame: np.ndarray) -> list[Detection]:
        """フレームからスティック先端と足首位置を検出する.

        肘→手首ベクトルを延長してスティック先端を推定する。
        肘が検出できない場合は手首位置をそのまま使用する。

        Args:
            frame: カメラからのフレーム画像（BGR形式）

        Returns:
            スティック先端と足首の検出結果リスト
        """
        if self._model is None:
            self.load_model()

        results = self._model(frame, verbose=False)
        detections: list[Detection] = []

        for result in results:
            if result.keypoints is None:
                continue

            for keypoints in result.keypoints:
                kpts = keypoints.data[0]  # shape: (17, 3) - x, y, confidence

                # スティック先端推定（左右）
                for elbow_idx, wrist_idx, label in [
                    (self.LEFT_ELBOW_IDX, self.LEFT_WRIST_IDX, "left_stick"),
                    (self.RIGHT_ELBOW_IDX, self.RIGHT_WRIST_IDX, "right_stick"),
                ]:
                    if wrist_idx >= len(kpts):
                        continue

                    wrist_x, wrist_y, wrist_conf = kpts[wrist_idx]
                    if wrist_conf.item() < self.MIN_CONFIDENCE:
                        continue

                    # 肘が検出できればスティック先端を推定
                    tip_x, tip_y = wrist_x.item(), wrist_y.item()
                    if elbow_idx < len(kpts):
                        elbow_x, elbow_y, elbow_conf = kpts[elbow_idx]
                        if elbow_conf.item() >= self.MIN_CONFIDENCE:
                            dx = tip_x - elbow_x.item()
                            dy = tip_y - elbow_y.item()
                            tip_x = tip_x + dx * self.STICK_EXTENSION_FACTOR
                            tip_y = tip_y + dy * self.STICK_EXTENSION_FACTOR

                    x_int, y_int = int(tip_x), int(tip_y)
                    detections.append(
                        Detection(
                            label=label,
                            confidence=float(wrist_conf.item()),
                            bbox=(x_int - 10, y_int - 10, x_int + 10, y_int + 10),
                            center=(x_int, y_int),
                        )
                    )

                # 足首検出（左右）
                for idx, label in [
                    (self.LEFT_ANKLE_IDX, "left_ankle"),
                    (self.RIGHT_ANKLE_IDX, "right_ankle"),
                ]:
                    if idx >= len(kpts):
                        continue

                    x, y, conf = kpts[idx]
                    x_int, y_int = int(x.item()), int(y.item())

                    if conf.item() < self.MIN_CONFIDENCE:
                        continue

                    detections.append(
                        Detection(
                            label=label,
                            confidence=float(conf.item()),
                            bbox=(x_int - 10, y_int - 10, x_int + 10, y_int + 10),
                            center=(x_int, y_int),
                        )
                    )

        return detections

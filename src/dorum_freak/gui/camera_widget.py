"""カメラ映像を表示するQtウィジェット."""

import cv2
import numpy as np
from PySide6.QtCore import Qt, QThread, Signal, Slot
from PySide6.QtGui import QImage, QPainter, QPixmap
from PySide6.QtWidgets import QLabel, QWidget


class CameraThread(QThread):
    """カメラキャプチャ用スレッド.

    別スレッドでカメラからフレームをキャプチャし、
    メインスレッドに通知することでUIをブロックしないようにする。
    """

    frame_received = Signal(np.ndarray)  # フレーム受信シグナル

    def __init__(self, camera_id: int = 0, parent=None) -> None:
        """カメラスレッドを初期化する.

        Args:
            camera_id: カメラデバイスID
            parent: 親オブジェクト
        """
        super().__init__(parent)
        self._camera_id = camera_id
        self._running = False
        self._cap = None

    def start_capture(self) -> None:
        """キャプチャを開始する."""
        self._running = True
        self.start()

    def stop_capture(self) -> None:
        """キャプチャを停止する."""
        self._running = False
        self.wait()

    def run(self) -> None:
        """キャプチャループ.

        カメラからフレームを取得し続け、シグナルで通知する。
        """
        self._cap = cv2.VideoCapture(self._camera_id)
        if not self._cap.isOpened():
            return

        while self._running:
            ret, frame = self._cap.read()
            if ret:
                # 鏡像にする（直感的操作のため）
                frame = cv2.flip(frame, 1)
                self.frame_received.emit(frame)

        self._cap.release()


class CameraWidget(QLabel):
    """カメラ映像を表示するウィジェット.

    OpenCVフレームを受け取り、Qtで表示する。
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        """カメラウィジェットを初期化する.

        Args:
            parent: 親ウィジェット
        """
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setMinimumSize(640, 480)
        self.setStyleSheet("background-color: black;")

    @Slot(np.ndarray)
    def update_frame(self, frame: np.ndarray) -> None:
        """フレームを更新する.

        Args:
            frame: OpenCVフレーム（BGR形式）
        """
        # BGR -> RGB変換
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        # numpy配列 -> QImage
        h, w, ch = rgb_frame.shape
        bytes_per_line = ch * w
        qimage = QImage(
            rgb_frame.data,
            w,
            h,
            bytes_per_line,
            QImage.Format.Format_RGB888,
        )

        # QPixmapに変換して表示
        pixmap = QPixmap.fromImage(qimage)
        self.setPixmap(pixmap.scaled(
            self.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation,
        ))

    def paintEvent(self, event) -> None:
        """ペイントイベント.

        背景を黒で塗りつぶす。
        """
        super().paintEvent(event)
        if self.pixmap() is None:
            painter = QPainter(self)
            painter.fillRect(self.rect(), Qt.GlobalColor.black)
            painter.setPen(Qt.GlobalColor.white)
            painter.drawText(
                self.rect(),
                Qt.AlignmentFlag.AlignCenter,
                "カメラ待機中..."
            )

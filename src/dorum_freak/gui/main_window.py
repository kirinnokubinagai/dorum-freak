"""メインウィンドウ: PySide6によるデスクトップアプリケーションのメインウィンドウ."""

import time

import cv2
import numpy as np
from PySide6.QtCore import Qt, QTimer, Slot
from PySide6.QtGui import QAction, QKeySequence, QKeyEvent
from PySide6.QtWidgets import (
    QApplication,
    QLabel,
    QMainWindow,
    QMessageBox,
    QVBoxLayout,
    QWidget,
)

from dorum_freak.ar.renderer import ARRenderer
from dorum_freak.audio.player import DrumSoundPlayer
from dorum_freak.audio.sound_generator import DrumSoundGenerator
from dorum_freak.config.drum_layout import DrumLayout
from dorum_freak.detection.detector import PoseStickDetector
from dorum_freak.detection.hit_detector import HitDetector
from dorum_freak.game.free_play import FreePlayMode
from dorum_freak.game.mode import GameMode
from dorum_freak.game.rhythm_game import RhythmGameMode
from dorum_freak.game.sample_charts import get_sample_charts
from dorum_freak.gui.camera_widget import CameraThread, CameraWidget
from dorum_freak.recording.recorder import DrumRecorder


class MainWindow(QMainWindow):
    """メインウィンドウ.

    カメラ映像を表示し、ドラムパッドをオーバーレイして、
    ヒット検出とゲームロジックを処理する。
    """

    def __init__(
        self,
        camera_id: int = 0,
        model_path: str | None = None,
        width: int = 640,
        height: int = 480,
    ) -> None:
        """メインウィンドウを初期化する.

        Args:
            camera_id: カメラデバイスID
            model_path: YOLOモデルのパス
            width: ウィンドウ幅
            height: ウィンドウ高さ
        """
        super().__init__()

        self._camera_id = camera_id
        self._width = width
        self._height = height

        # ウィンドウ設定
        self.setWindowTitle("dorum-freak v0.1.0")
        self.resize(width, height)
        self.setMinimumSize(640, 480)

        # レイアウト・検出・オーディオ
        self._layout = DrumLayout.for_resolution(width, height)
        self._detector = PoseStickDetector(model_path)
        self._hit_detector = HitDetector(self._layout)
        self._ar_renderer = ARRenderer(self._layout)

        # オーディオ
        self._player = DrumSoundPlayer(sample_rate=44100)
        self._setup_sounds()

        # 録音
        self._recorder = DrumRecorder()

        # ゲームモード
        self._modes: list[GameMode] = []
        self._current_mode_idx = 0
        self._setup_modes()

        # UI構築
        self._setup_ui()
        self._setup_menu_bar()

        # カメラスレッド
        self._camera_thread = CameraThread(camera_id, self)
        self._camera_thread.frame_received.connect(self._on_frame_received)

        # ゲームループタイマー（30 FPS）
        self._game_timer = QTimer(self)
        self._game_timer.timeout.connect(self._game_loop)
        self._game_timer.setInterval(33)  # ~30 FPS

        # FPS計算
        self._fps = 0.0
        self._frame_count = 0
        self._prev_fps_time = time.time()

        # デバッグ表示フラグ
        self._show_debug = False

        # 現在のフレーム（AR描画用）
        self._current_frame: np.ndarray | None = None
        self._current_detections: list = []

    def _setup_sounds(self) -> None:
        """合成ドラム音源を生成してロードする."""
        generator = DrumSoundGenerator()
        self._player.load_generated(generator.generate_all())

    def _setup_modes(self) -> None:
        """ゲームモードを初期化する."""
        free_play = FreePlayMode(self._player, self._recorder)

        charts = get_sample_charts()
        rhythm_game = RhythmGameMode(
            player=self._player,
            layout=self._layout,
            charts=charts,
            screen_width=self._width,
            screen_height=self._height,
        )

        self._modes = [free_play, rhythm_game]
        self._current_mode_idx = 0

    def _setup_ui(self) -> None:
        """UIを構築する."""
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)

        # カメラウィジェット
        self._camera_widget = CameraWidget()
        layout.addWidget(self._camera_widget)

        # ステータスバー
        self._status_label = QLabel("準備中...")
        self.statusBar().addWidget(self._status_label)

    def _setup_menu_bar(self) -> None:
        """メニューバーを構築する."""
        menubar = self.menuBar()

        # ファイルメニュー
        file_menu = menubar.addMenu("ファイル(&F)")

        quit_action = QAction("終了(&Q)", self)
        quit_action.setShortcut(QKeySequence.StandardKey.Quit)
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

        # 表示メニュー
        view_menu = menubar.addMenu("表示(&V)")

        debug_action = QAction("デバッグ表示(&D)", self)
        debug_action.setShortcut(QKeySequence("Ctrl+D"))
        debug_action.setCheckable(True)
        debug_action.triggered.connect(self._toggle_debug)
        view_menu.addAction(debug_action)

        # ゲームメニュー
        game_menu = menubar.addMenu("ゲーム(&G)")

        mode_action = QAction("モード切替(&M)", self)
        mode_action.setShortcut(QKeySequence("Ctrl+M"))
        mode_action.triggered.connect(self.switch_mode)
        game_menu.addAction(mode_action)

        record_action = QAction("録音切替(&R)", self)
        record_action.setShortcut(QKeySequence("Ctrl+R"))
        record_action.triggered.connect(self._toggle_recording)
        game_menu.addAction(record_action)

        # ヘルプメニュー
        help_menu = menubar.addMenu("ヘルプ(&H)")

        about_action = QAction("バージョン情報(&A)", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    @property
    def current_mode(self) -> GameMode:
        """現在のゲームモードを返す."""
        return self._modes[self._current_mode_idx]

    def switch_mode(self) -> None:
        """次のゲームモードに切り替える."""
        if len(self._modes) <= 1:
            return

        self.current_mode.on_exit()
        self._current_mode_idx = (self._current_mode_idx + 1) % len(self._modes)
        self.current_mode.on_enter()
        self._hit_detector.reset()

        mode_name = "フリープレイ" if self._current_mode_idx == 0 else "リズムゲーム"
        self._status_label.setText(f"モード: {mode_name}")

    def _toggle_debug(self, checked: bool) -> None:
        """デバッグ表示を切り替える.

        Args:
            checked: チェック状態
        """
        self._show_debug = checked

    def _toggle_recording(self) -> None:
        """録音を切り替える."""
        mode = self.current_mode
        if isinstance(mode, FreePlayMode):
            mode.toggle_recording()

    def _show_about(self) -> None:
        """バージョン情報を表示する."""
        QMessageBox.about(
            self,
            "dorum-freakについて",
            """
            <h3>dorum-freak v0.1.0</h3>
            <p>エアドラム リズムゲーム</p>
            <p>カメラとYOLO検出を使用して、ドラムスティックの動きを検知します。</p>
            <p>操作方法:</p>
            <ul>
            <li><b>Q</b>: 終了</li>
            <li><b>R</b>: 録音</li>
            <li><b>M</b>: モード切替</li>
            <li><b>D</b>: デバッグ表示</li>
            </ul>
            """,
        )

    @Slot(np.ndarray)
    def _on_frame_received(self, frame: np.ndarray) -> None:
        """カメラからフレームを受信した.

        Args:
            frame: OpenCVフレーム（BGR形式）
        """
        # 検出パイプライン
        detections = self._detector.detect(frame)
        self._current_detections = detections

        # ヒット検出
        current_time = time.time()
        hits = self._hit_detector.detect_hits(detections, current_time)

        # モード更新
        self.current_mode.update(hits, current_time)

        # AR描画
        frame = self._ar_renderer.render_drum_pads(frame)
        frame = self._render_hit_feedback(frame, hits)
        frame = self.current_mode.render(frame)
        frame = self._render_hud(frame)

        if self._show_debug:
            frame = self._render_debug(frame, detections)

        # 表示用フレームを保存
        self._current_frame = frame

        # FPS更新
        self._update_fps()

    def _game_loop(self) -> None:
        """ゲームループ（タイマーから定期的に呼ばれる）."""
        if self._current_frame is not None:
            # カメラウィジェットにフレームを表示
            self._camera_widget.update_frame(self._current_frame)

    def _update_fps(self) -> None:
        """FPSを更新する."""
        self._frame_count += 1
        elapsed = time.time() - self._prev_fps_time
        if elapsed >= 1.0:
            self._fps = self._frame_count / elapsed
            self._frame_count = 0
            self._prev_fps_time = time.time()

            mode_name = "フリープレイ" if self._current_mode_idx == 0 else "リズムゲーム"
            self._status_label.setText(f"FPS: {self._fps:.1f} | モード: {mode_name}")

    def _render_hit_feedback(self, frame: np.ndarray, hits: list) -> np.ndarray:
        """ヒット時のフラッシュフィードバックを描画する.

        Args:
            frame: 描画対象のフレーム
            hits: 現在のヒットイベントリスト

        Returns:
            描画後のフレーム
        """
        for hit in hits:
            pad = hit.pad
            # Flash effect: bright circle
            cv2.circle(frame, (pad.x, pad.y), pad.radius + 5, (255, 255, 255), 3)
            cv2.circle(frame, (pad.x, pad.y), pad.radius + 10, pad.color, 2)

        return frame

    def _render_hud(self, frame: np.ndarray) -> np.ndarray:
        """HUD（ヘッズアップディスプレイ）を描画する.

        Args:
            frame: 描画対象のフレーム

        Returns:
            描画後のフレーム
        """
        h, w = frame.shape[:2]

        # FPS
        cv2.putText(
            frame,
            f"FPS: {self._fps:.1f}",
            (w - 130, h - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (200, 200, 200),
            1,
        )

        # Controls help
        cv2.putText(
            frame,
            "Q:Quit R:Rec M:Mode D:Debug",
            (10, h - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.4,
            (150, 150, 150),
            1,
        )

        return frame

    def _render_debug(self, frame: np.ndarray, detections: list) -> np.ndarray:
        """デバッグ情報を描画する.

        Args:
            frame: 描画対象のフレーム
            detections: 検出結果リスト

        Returns:
            描画後のフレーム
        """
        for det in detections:
            # Draw detection point
            cv2.circle(frame, det.center, 5, (0, 0, 255), -1)
            # Draw label
            cv2.putText(
                frame,
                f"{det.label} {det.confidence:.2f}",
                (det.center[0] + 10, det.center[1]),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.4,
                (0, 0, 255),
                1,
            )
            # Draw bounding box
            x1, y1, x2, y2 = det.bbox
            cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 1)

        return frame

    def keyPressEvent(self, event: QKeyEvent) -> None:
        """キー押下イベントを処理する.

        Args:
            event: キーイベント
        """
        key = event.key()
        modifier = event.modifiers()

        # Ctrlキー+キーのショートカットはメニューで処理される
        if modifier == Qt.KeyboardModifier.ControlModifier:
            super().keyPressEvent(event)
            return

        # キーボードショートカット
        if key == Qt.Key.Key_Q:
            self.close()
        elif key == Qt.Key.Key_R:
            self._toggle_recording()
        elif key == Qt.Key.Key_M:
            self.switch_mode()
        elif key == Qt.Key.Key_D:
            self._show_debug = not self._show_debug
        elif key == Qt.Key.Key_Space:
            mode = self.current_mode
            if isinstance(mode, RhythmGameMode):
                mode.start_game()
        elif key == Qt.Key.Key_N:
            mode = self.current_mode
            if isinstance(mode, RhythmGameMode):
                mode.select_next_chart()
        else:
            super().keyPressEvent(event)

    def start(self) -> None:
        """アプリケーションを開始する."""
        self._player.start()
        self.current_mode.on_enter()
        self._camera_thread.start_capture()
        self._game_timer.start()
        self._status_label.setText("実行中")

    def closeEvent(self, event) -> None:
        """ウィンドウクローズイベント.

        Args:
            event: クローズイベント
        """
        self._game_timer.stop()
        self._camera_thread.stop_capture()
        self.current_mode.on_exit()
        self._player.stop()
        event.accept()

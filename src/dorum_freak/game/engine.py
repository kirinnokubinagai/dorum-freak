"""ゲームエンジンモジュール: メインループとモジュール統合."""

import time

import cv2
import numpy as np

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
from dorum_freak.recording.recorder import DrumRecorder


class GameEngine:
    """ゲームエンジン: カメラ・検出・ヒット判定・モード管理のメインループ.

    カメラキャプチャ → YOLO検出 → ヒット判定 → モード更新 → 描画
    のパイプラインを管理する。
    """

    def __init__(
        self,
        camera_id: int = 0,
        model_path: str | None = None,
        width: int = 640,
        height: int = 480,
    ) -> None:
        """ゲームエンジンを初期化する.

        Args:
            camera_id: カメラデバイスID
            model_path: YOLOモデルのパス
            width: カメラ解像度の幅
            height: カメラ解像度の高さ
        """
        self._camera_id = camera_id
        self._width = width
        self._height = height

        # Layout
        self._layout = DrumLayout.for_resolution(width, height)

        # Detection
        self._detector = PoseStickDetector(model_path)
        self._hit_detector = HitDetector(self._layout)

        # Audio
        self._player = DrumSoundPlayer(sample_rate=44100)
        self._setup_sounds()

        # Recording
        self._recorder = DrumRecorder()

        # AR
        self._ar_renderer = ARRenderer(self._layout)

        # Game modes
        self._modes: list[GameMode] = []
        self._current_mode_idx = 0
        self._setup_modes()

        # State
        self._running = False
        self._show_debug = False
        self._fps = 0.0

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

    def add_mode(self, mode: GameMode) -> None:
        """ゲームモードを追加する.

        Args:
            mode: 追加するゲームモード
        """
        self._modes.append(mode)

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

    def run(self) -> None:
        """メインループを開始する."""
        cap = cv2.VideoCapture(self._camera_id)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._height)

        if not cap.isOpened():
            print("カメラを開けませんでした")
            return

        self._player.start()
        self._running = True
        self.current_mode.on_enter()

        prev_time = time.time()
        frame_count = 0

        try:
            while self._running:
                ret, frame = cap.read()
                if not ret:
                    break

                # Mirror the frame for intuitive interaction
                frame = cv2.flip(frame, 1)

                current_time = time.time()

                # FPS calculation
                frame_count += 1
                elapsed = current_time - prev_time
                if elapsed >= 1.0:
                    self._fps = frame_count / elapsed
                    frame_count = 0
                    prev_time = current_time

                # Detection pipeline
                detections = self._detector.detect(frame)
                hits = self._hit_detector.detect_hits(detections, current_time)

                # Update current mode
                self.current_mode.update(hits, current_time)

                # Render
                frame = self._ar_renderer.render_drum_pads(frame)
                frame = self._render_hit_feedback(frame, hits)
                frame = self.current_mode.render(frame)
                frame = self._render_hud(frame)

                if self._show_debug:
                    frame = self._render_debug(frame, detections)

                cv2.imshow("dorum-freak", frame)

                # Key handling
                key = cv2.waitKey(1) & 0xFF
                self._handle_key(key)

        finally:
            self.current_mode.on_exit()
            self._player.stop()
            cap.release()
            cv2.destroyAllWindows()

    def _handle_key(self, key: int) -> None:
        """キー入力を処理する.

        Args:
            key: 押されたキーのコード
        """
        if key == ord("q"):
            self._running = False
        elif key == ord("r"):
            mode = self.current_mode
            if isinstance(mode, FreePlayMode):
                mode.toggle_recording()
        elif key == ord("m"):
            self.switch_mode()
        elif key == ord("d"):
            self._show_debug = not self._show_debug
        elif key == ord(" "):
            mode = self.current_mode
            if isinstance(mode, RhythmGameMode):
                mode.start_game()
        elif key == ord("n"):
            mode = self.current_mode
            if isinstance(mode, RhythmGameMode):
                mode.select_next_chart()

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

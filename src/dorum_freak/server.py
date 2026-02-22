"""WebSocketサーバー: Electronフロントエンドとの通信."""

import asyncio
import base64
import json
import logging
import threading
import time

import cv2
import numpy as np
import websockets
from websockets.asyncio.server import serve

from dorum_freak.audio.player import DrumSoundPlayer
from dorum_freak.audio.sound_generator import DrumSoundGenerator
from dorum_freak.config.drum_layout import DrumLayout
from dorum_freak.detection.detector import PoseStickDetector
from dorum_freak.detection.hit_detector import HitDetector
from dorum_freak.game.free_play import FreePlayMode
from dorum_freak.game.mode import GameMode
from dorum_freak.game.rhythm_game import RhythmGameMode
from dorum_freak.game.sample_charts import get_sample_charts
from dorum_freak.audio.metronome import Metronome
from dorum_freak.recording.recorder import DrumRecorder

logger = logging.getLogger(__name__)

JPEG_QUALITY = 70


class DrumServer:
    """WebSocketサーバーでカメラ映像と検出結果をElectronに配信する."""

    def __init__(
        self,
        camera_id: int = 0,
        model_path: str | None = None,
        width: int = 1280,
        height: int = 720,
        port: int = 8765,
    ) -> None:
        """サーバーを初期化する.

        Args:
            camera_id: カメラデバイスID
            model_path: YOLOモデルのパス
            width: カメラ解像度の幅
            height: カメラ解像度の高さ
            port: WebSocketポート番号
        """
        self._camera_id = camera_id
        self._width = width
        self._height = height
        self._port = port

        # Layout
        self._layout = DrumLayout.for_resolution(width, height)

        # Detection
        self._detector = PoseStickDetector(model_path)
        self._hit_detector = HitDetector(self._layout)

        # Audio
        self._player = DrumSoundPlayer(sample_rate=44100)
        generator = DrumSoundGenerator()
        self._player.load_generated(generator.generate_all())

        # Recording
        self._recorder = DrumRecorder()

        # Metronome
        self._metronome = Metronome(self._player)

        # Game modes
        self._modes: list[GameMode] = []
        self._current_mode_idx = 0
        self._setup_modes()

        # State
        self._running = False
        self._show_debug = False
        self._fps = 0.0
        self._clients: set = set()
        self._lock = threading.Lock()

        # Camera thread data
        self._latest_message: str | None = None
        self._message_event = asyncio.Event()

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

    def _camera_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        """カメラキャプチャと検出のメインループ（別スレッド）."""
        cap = cv2.VideoCapture(self._camera_id)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, self._width)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, self._height)

        if not cap.isOpened():
            logger.error("カメラを開けませんでした (ID: %d)", self._camera_id)
            return

        self._player.start()
        self.current_mode.on_enter()

        prev_time = time.time()
        frame_count = 0

        try:
            while self._running:
                ret, frame = cap.read()
                if not ret:
                    continue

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

                # Update hi-hat state from foot detections
                self._hit_detector.update_hihat_state(detections)

                # Dynamically switch hi-hat sound
                hihat_pad = next(
                    (p for p in self._layout.pads if p.name == "HiHat"), None
                )
                if hihat_pad:
                    hihat_pad.sound_name = (
                        "hihat_open" if self._hit_detector.hihat_open else "hihat_closed"
                    )

                hits = self._hit_detector.detect_hits(detections, current_time)

                # Update game mode (includes audio playback)
                self.current_mode.update(hits, current_time)

                # Update metronome
                self._metronome.update(current_time)

                # Encode frame as JPEG
                encode_params = [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY]
                _, buffer = cv2.imencode(".jpg", frame, encode_params)
                frame_b64 = base64.b64encode(buffer).decode("ascii")

                # Build message
                detection_data = [
                    {
                        "label": d.label,
                        "center": list(d.center),
                        "confidence": round(d.confidence, 3),
                    }
                    for d in detections
                ]

                hit_data = [
                    {
                        "pad_name": h.pad.name,
                        "sound_name": h.pad.sound_name,
                        "velocity": h.velocity,
                    }
                    for h in hits
                ]

                message = json.dumps(
                    {
                        "type": "frame",
                        "frame": frame_b64,
                        "timestamp": current_time,
                        "detections": detection_data,
                        "hits": hit_data,
                        "game_state": {
                            **self.current_mode.get_state(),
                            "fps": round(self._fps, 1),
                        },
                        "drum_layout": self._layout.to_dict(),
                        "hihat_open": self._hit_detector.hihat_open,
                        "metronome": self._metronome.get_state(),
                    }
                )

                with self._lock:
                    self._latest_message = message

                loop.call_soon_threadsafe(self._message_event.set)

        finally:
            self.current_mode.on_exit()
            self._player.stop()
            cap.release()

    async def _broadcast(self) -> None:
        """最新メッセージを全クライアントにブロードキャストする."""
        while self._running:
            await self._message_event.wait()
            self._message_event.clear()

            with self._lock:
                message = self._latest_message

            if message is None:
                continue

            if not self._clients:
                continue

            dead = set()
            for ws in self._clients.copy():
                try:
                    await ws.send(message)
                except websockets.exceptions.ConnectionClosed:
                    dead.add(ws)

            self._clients -= dead

    async def _handle_client(self, websocket: websockets.asyncio.server.ServerConnection) -> None:
        """クライアント接続を処理する."""
        self._clients.add(websocket)
        logger.info("クライアント接続: %s", websocket.remote_address)

        try:
            async for raw in websocket:
                try:
                    msg = json.loads(raw)
                except json.JSONDecodeError:
                    continue

                self._handle_command(msg)
        except websockets.exceptions.ConnectionClosed:
            pass
        finally:
            self._clients.discard(websocket)
            logger.info("クライアント切断: %s", websocket.remote_address)

    def _handle_command(self, msg: dict) -> None:
        """Electronからのコマンドを処理する."""
        cmd_type = msg.get("type", "")

        if cmd_type == "update_pad":
            self._layout.update_pad_position(
                msg["pad_name"],
                int(msg["x"]),
                int(msg["y"]),
            )
        elif cmd_type == "switch_mode":
            self.switch_mode()
        elif cmd_type == "start_game":
            mode = self.current_mode
            if isinstance(mode, RhythmGameMode):
                mode.start_game()
        elif cmd_type == "next_chart":
            mode = self.current_mode
            if isinstance(mode, RhythmGameMode):
                mode.select_next_chart()
        elif cmd_type == "toggle_recording":
            mode = self.current_mode
            if isinstance(mode, FreePlayMode):
                mode.toggle_recording()
        elif cmd_type == "toggle_debug":
            self._show_debug = not self._show_debug
        elif cmd_type == "toggle_metronome":
            self._metronome.toggle()
        elif cmd_type == "bpm_up":
            self._metronome.set_bpm(self._metronome.bpm + 5)
        elif cmd_type == "bpm_down":
            self._metronome.set_bpm(self._metronome.bpm - 5)
        elif cmd_type == "toggle_double_kick":
            self._hit_detector.toggle_double_kick()

    async def start(self) -> None:
        """WebSocketサーバーを起動する."""
        self._running = True
        loop = asyncio.get_event_loop()
        self._message_event = asyncio.Event()

        # Start camera thread
        camera_thread = threading.Thread(
            target=self._camera_loop, args=(loop,), daemon=True
        )
        camera_thread.start()

        # Start broadcast task
        broadcast_task = asyncio.create_task(self._broadcast())

        logger.info("WebSocketサーバー起動: ws://localhost:%d", self._port)
        print(f"DORUM_SERVER_READY:{self._port}", flush=True)

        try:
            async with serve(self._handle_client, "localhost", self._port):
                await asyncio.Future()  # Run forever
        except asyncio.CancelledError:
            pass
        finally:
            self._running = False
            broadcast_task.cancel()
            camera_thread.join(timeout=5.0)


def run_server(
    camera_id: int = 0,
    model_path: str | None = None,
    width: int = 1280,
    height: int = 720,
    port: int = 8765,
) -> None:
    """WebSocketサーバーを実行する.

    Args:
        camera_id: カメラデバイスID
        model_path: YOLOモデルのパス
        width: カメラ解像度の幅
        height: カメラ解像度の高さ
        port: WebSocketポート番号
    """
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    server = DrumServer(
        camera_id=camera_id,
        model_path=model_path,
        width=width,
        height=height,
        port=port,
    )

    try:
        asyncio.run(server.start())
    except KeyboardInterrupt:
        logger.info("サーバー停止")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="dorum-freak WebSocket server")
    parser.add_argument("--camera", type=int, default=0)
    parser.add_argument("--model", type=str, default=None)
    parser.add_argument("--width", type=int, default=1280)
    parser.add_argument("--height", type=int, default=720)
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    run_server(
        camera_id=args.camera,
        model_path=args.model,
        width=args.width,
        height=args.height,
        port=args.port,
    )

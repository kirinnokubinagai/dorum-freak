"""低遅延ポリフォニックオーディオ再生モジュール."""

import threading
from pathlib import Path

import numpy as np
import sounddevice as sd
import soundfile as sf


class DrumSoundPlayer:
    """ドラム音源をポリフォニックで低遅延再生する.

    sd.OutputStreamのコールバック方式を使用し、複数の音を
    同時にミキシングして再生する。スレッドセーフ。
    """

    def __init__(
        self, sounds_dir: str | Path | None = None, sample_rate: int = 44100
    ) -> None:
        """プレーヤーを初期化する.

        Args:
            sounds_dir: 音源ファイルが格納されたディレクトリパス
            sample_rate: サンプルレート（Hz）
        """
        self._sounds_dir = Path(sounds_dir) if sounds_dir else None
        self._sounds: dict[str, np.ndarray] = {}
        self._sample_rate = sample_rate
        self._active_voices: list[dict[str, int | float | np.ndarray]] = []
        self._lock = threading.Lock()
        self._stream: sd.OutputStream | None = None

    def start(self) -> None:
        """オーディオストリームを開始する."""
        if self._stream is not None:
            return
        self._stream = sd.OutputStream(
            samplerate=self._sample_rate,
            channels=1,
            dtype="float32",
            callback=self._audio_callback,
            blocksize=256,
        )
        self._stream.start()

    def stop(self) -> None:
        """オーディオストリームを停止する."""
        if self._stream is not None:
            self._stream.stop()
            self._stream.close()
            self._stream = None

    def load_sound(self, name: str, file_path: str | Path) -> None:
        """音源ファイルをメモリにロードする.

        Args:
            name: 音源の識別名（例: "snare", "hihat"）
            file_path: 音源ファイルのパス
        """
        data, sample_rate = sf.read(str(file_path), dtype="float32")
        if data.ndim > 1:
            data = data.mean(axis=1)
        if sample_rate != self._sample_rate:
            ratio = self._sample_rate / sample_rate
            new_length = int(len(data) * ratio)
            indices = np.linspace(0, len(data) - 1, new_length)
            data = np.interp(indices, np.arange(len(data)), data).astype(np.float32)
        self._sounds[name] = data

    def load_generated(self, sounds: dict[str, tuple[np.ndarray, int]]) -> None:
        """合成された音源をロードする.

        Args:
            sounds: DrumSoundGenerator.generate_all()の戻り値
        """
        for name, (data, _sample_rate) in sounds.items():
            self._sounds[name] = data

    def play(self, name: str, velocity: int = 127) -> None:
        """指定した音源を再生する.

        Args:
            name: 再生する音源の識別名
            velocity: MIDIベロシティ（0-127）で音量を制御
        """
        if name not in self._sounds:
            return

        volume = velocity / 127.0
        with self._lock:
            self._active_voices.append(
                {
                    "data": self._sounds[name],
                    "position": 0,
                    "volume": volume,
                }
            )

    def stop_all(self) -> None:
        """すべての再生中の音を停止する."""
        with self._lock:
            self._active_voices.clear()

    def _audio_callback(
        self,
        outdata: np.ndarray,
        frames: int,
        _time_info: object,
        _status: sd.CallbackFlags,
    ) -> None:
        """オーディオストリームのコールバック.

        アクティブなボイスをミキシングして出力バッファに書き込む。
        """
        outdata.fill(0)

        with self._lock:
            finished = []
            for i, voice in enumerate(self._active_voices):
                data = voice["data"]
                pos = voice["position"]
                vol = voice["volume"]
                remaining = len(data) - pos
                n = min(frames, remaining)

                if n > 0:
                    outdata[:n, 0] += data[pos : pos + n] * vol
                    voice["position"] = pos + n

                if pos + n >= len(data):
                    finished.append(i)

            for i in reversed(finished):
                self._active_voices.pop(i)

        np.clip(outdata, -1.0, 1.0, out=outdata)

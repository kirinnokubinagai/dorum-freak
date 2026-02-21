"""低遅延オーディオ再生モジュール."""

from pathlib import Path

import numpy as np
import sounddevice as sd
import soundfile as sf


class DrumSoundPlayer:
    """ドラム音源を低遅延で再生する."""

    def __init__(self, sounds_dir: str | Path | None = None) -> None:
        """プレーヤーを初期化する.

        Args:
            sounds_dir: 音源ファイルが格納されたディレクトリパス
        """
        self._sounds_dir = Path(sounds_dir) if sounds_dir else None
        self._sounds: dict[str, tuple[np.ndarray, int]] = {}
        self._sample_rate = 44100

    def load_sound(self, name: str, file_path: str | Path) -> None:
        """音源ファイルをメモリにロードする.

        Args:
            name: 音源の識別名（例: "snare", "hihat"）
            file_path: 音源ファイルのパス
        """
        data, sample_rate = sf.read(str(file_path), dtype="float32")
        self._sounds[name] = (data, sample_rate)
        self._sample_rate = sample_rate

    def play(self, name: str) -> None:
        """指定した音源を再生する.

        Args:
            name: 再生する音源の識別名
        """
        if name not in self._sounds:
            return

        data, sample_rate = self._sounds[name]
        sd.play(data, sample_rate)

    def stop_all(self) -> None:
        """すべての再生を停止する."""
        sd.stop()

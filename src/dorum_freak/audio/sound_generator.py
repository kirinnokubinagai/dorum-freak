"""ドラム音源合成モジュール: numpyで高品質ドラム音を生成する."""

import numpy as np

SAMPLE_RATE = 44100


class DrumSoundGenerator:
    """numpyを使用して高品質ドラム音を合成する.

    キック、スネア、ハイハット、タム、シンバルなど標準的な
    ドラムセットの音源を多層合成で生成する。IIRフィルタを
    使用して周波数特性を制御し、リアルな音色を実現する。
    """

    def __init__(self, sample_rate: int = SAMPLE_RATE) -> None:
        """サンプルレートを指定して初期化する.

        Args:
            sample_rate: オーディオサンプルレート（Hz）。デフォルトは44100
        """
        self._sample_rate = sample_rate

    def generate_all(self) -> dict[str, tuple[np.ndarray, int]]:
        """全ドラム音源を生成して返す.

        Returns:
            音源名をキー、(音声データ, サンプルレート)のタプルを値とする辞書
        """
        return {
            "kick": (self.generate_kick(), self._sample_rate),
            "snare": (self.generate_snare(), self._sample_rate),
            "hihat_closed": (self.generate_hihat_closed(), self._sample_rate),
            "hihat_open": (self.generate_hihat_open(), self._sample_rate),
            "tom_high": (self.generate_tom(350, 250), self._sample_rate),
            "tom_mid": (self.generate_tom(250, 180), self._sample_rate),
            "tom_low": (self.generate_tom(180, 100), self._sample_rate),
            "crash": (self.generate_crash(), self._sample_rate),
            "ride": (self.generate_ride(), self._sample_rate),
            "metronome_down": (self.generate_metronome_click(1000), self._sample_rate),
            "metronome_up": (self.generate_metronome_click(800, volume=0.6), self._sample_rate),
        }

    def generate_kick(self, duration: float = 0.5) -> np.ndarray:
        """キックドラム音を生成する（3層合成）.

        トランジェント（高周波クリック）、ボディ（低周波スイープ）、
        サブベース（持続低音）を合成する。

        Args:
            duration: 音声の長さ（秒）

        Returns:
            float32型の音声サンプル配列
        """
        t = np.linspace(0, duration, int(self._sample_rate * duration), dtype=np.float32)

        # トランジェント: 2000Hz→100Hz 5msスイープ
        click_freq = 2000 * np.exp(-400 * t) + 100
        click_phase = 2 * np.pi * np.cumsum(click_freq) / self._sample_rate
        click_env = np.exp(-200 * t)
        transient = np.sin(click_phase) * click_env * 0.4

        # ボディ: 150Hz→40Hz指数減衰
        body_freq = 150 * np.exp(-5 * t) + 40
        body_phase = 2 * np.pi * np.cumsum(body_freq) / self._sample_rate
        body_env = np.exp(-6 * t)
        body = np.sin(body_phase) * body_env * 0.7

        # サブベース: 50Hz持続
        sub_env = np.exp(-3 * t)
        sub = np.sin(2 * np.pi * 50 * t) * sub_env * 0.3

        mixed = transient + body + sub
        return self._soft_clip(mixed * 0.8).astype(np.float32)

    def generate_snare(self, duration: float = 0.35) -> np.ndarray:
        """スネアドラム音を生成する（4層合成）.

        トーン、ワイヤーノイズ、シェル共鳴、トランジェントを合成する。

        Args:
            duration: 音声の長さ（秒）

        Returns:
            float32型の音声サンプル配列
        """
        t = np.linspace(0, duration, int(self._sample_rate * duration), dtype=np.float32)
        rng = np.random.default_rng(42)

        # トーン: 200Hz正弦波
        tone = np.sin(2 * np.pi * 200 * t) * np.exp(-12 * t) * 0.35

        # ワイヤーノイズ: バンドパスフィルタ付き
        noise = rng.standard_normal(len(t)).astype(np.float32)
        wire = self._apply_highpass(noise, 2000.0) * np.exp(-10 * t) * 0.45

        # シェル共鳴: 150Hz減衰振動
        shell = np.sin(2 * np.pi * 150 * t) * np.exp(-15 * t) * 0.15

        # トランジェント: 5000Hz→1000Hz短スイープ
        trans_freq = 5000 * np.exp(-300 * t) + 1000
        trans_phase = 2 * np.pi * np.cumsum(trans_freq) / self._sample_rate
        trans_env = np.exp(-150 * t)
        transient = np.sin(trans_phase) * trans_env * 0.25

        mixed = tone + wire + shell + transient
        return (mixed * 0.7).astype(np.float32)

    def generate_hihat_closed(self, duration: float = 0.12) -> np.ndarray:
        """クローズドハイハット音を生成する.

        ハイパスフィルタ付きノイズとメタリック成分を合成する。

        Args:
            duration: 音声の長さ（秒）

        Returns:
            float32型の音声サンプル配列
        """
        t = np.linspace(0, duration, int(self._sample_rate * duration), dtype=np.float32)
        rng = np.random.default_rng(123)

        # ハイパスフィルタ付きノイズ
        noise = rng.standard_normal(len(t)).astype(np.float32)
        filtered = self._apply_highpass(noise, 8000.0)
        noise_env = np.exp(-50 * t)

        # メタリック成分（非整数倍音）
        metallic = (
            np.sin(2 * np.pi * 6317 * t) * 0.08
            + np.sin(2 * np.pi * 7500 * t) * 0.06
            + np.sin(2 * np.pi * 9200 * t) * 0.04
        )
        metallic_env = np.exp(-40 * t)

        mixed = filtered * noise_env * 0.35 + metallic * metallic_env
        return mixed.astype(np.float32)

    def generate_hihat_open(self, duration: float = 0.5) -> np.ndarray:
        """オープンハイハット音を生成する.

        クローズドより長い減衰で開いたシンバルの余韻を表現する。

        Args:
            duration: 音声の長さ（秒）

        Returns:
            float32型の音声サンプル配列
        """
        t = np.linspace(0, duration, int(self._sample_rate * duration), dtype=np.float32)
        rng = np.random.default_rng(456)

        # ハイパスフィルタ付きノイズ（遅い減衰）
        noise = rng.standard_normal(len(t)).astype(np.float32)
        filtered = self._apply_highpass(noise, 6000.0)
        noise_env = np.exp(-5 * t)

        # メタリック成分
        metallic = (
            np.sin(2 * np.pi * 6317 * t) * 0.08
            + np.sin(2 * np.pi * 7500 * t) * 0.06
            + np.sin(2 * np.pi * 9200 * t) * 0.04
        )
        metallic_env = np.exp(-4 * t)

        # ローパスで若干暗い音色
        mixed = filtered * noise_env * 0.3 + metallic * metallic_env
        mixed = self._apply_lowpass(mixed, 12000.0)
        return (mixed * 0.9).astype(np.float32)

    def generate_tom(self, freq_start: float, freq_end: float, duration: float = 0.4) -> np.ndarray:
        """タム音を生成する.

        周波数スイープとハーモニクスでリアルなタム音を合成する。

        Args:
            freq_start: 開始周波数（Hz）
            freq_end: 終了周波数（Hz）
            duration: 音声の長さ（秒）

        Returns:
            float32型の音声サンプル配列
        """
        t = np.linspace(0, duration, int(self._sample_rate * duration), dtype=np.float32)

        # メイントーン: 周波数スイープ
        sweep_rate = np.log(freq_end / freq_start) / duration
        freq = freq_start * np.exp(sweep_rate * t)
        phase = 2 * np.pi * np.cumsum(freq) / self._sample_rate
        tone_env = np.exp(-6 * t)
        tone = np.sin(phase) * tone_env * 0.6

        # アタック: 倍音付きトランジェント
        attack_freq = freq_start * 2
        attack = np.sin(2 * np.pi * attack_freq * t) * np.exp(-30 * t) * 0.2

        # ボディ共鳴: 2倍音、3倍音
        harm2 = np.sin(phase * 2) * tone_env * 0.08
        harm3 = np.sin(phase * 3) * tone_env * 0.04

        mixed = tone + attack + harm2 + harm3
        return (mixed * 0.7).astype(np.float32)

    def generate_crash(self, duration: float = 1.5) -> np.ndarray:
        """クラッシュシンバル音を生成する.

        メタリック倍音とノイズの長いサステインで合成する。

        Args:
            duration: 音声の長さ（秒）

        Returns:
            float32型の音声サンプル配列
        """
        t = np.linspace(0, duration, int(self._sample_rate * duration), dtype=np.float32)
        rng = np.random.default_rng(789)

        # メタリック非整数倍音
        harmonics = (
            np.sin(2 * np.pi * 340 * t) * 0.10
            + np.sin(2 * np.pi * 800 * t) * 0.08
            + np.sin(2 * np.pi * 1200 * t) * 0.06
            + np.sin(2 * np.pi * 3000 * t) * 0.04
        )

        # ノイズ層（バンドパス的）
        noise = rng.standard_normal(len(t)).astype(np.float32)
        noise = self._apply_highpass(noise, 1000.0)

        envelope = np.exp(-2 * t)
        attack = np.minimum(t * 100, 1.0)  # 10msアタック

        mixed = (noise * 0.25 + harmonics) * envelope * attack
        return (mixed * 0.5).astype(np.float32)

    def generate_ride(self, duration: float = 1.0) -> np.ndarray:
        """ライドシンバル音を生成する.

        ピン音、ベル、サステインを合成する。

        Args:
            duration: 音声の長さ（秒）

        Returns:
            float32型の音声サンプル配列
        """
        t = np.linspace(0, duration, int(self._sample_rate * duration), dtype=np.float32)
        rng = np.random.default_rng(321)

        # ピン音（シャープなアタック）
        pin = (
            np.sin(2 * np.pi * 500 * t) * 0.12
            + np.sin(2 * np.pi * 1200 * t) * 0.08
            + np.sin(2 * np.pi * 2400 * t) * 0.05
        )
        pin_env = np.exp(-5 * t)

        # ベル成分
        bell = np.sin(2 * np.pi * 3000 * t) * 0.04
        bell_env = np.exp(-8 * t)

        # サステイン: フィルタード・ノイズ
        noise = rng.standard_normal(len(t)).astype(np.float32)
        noise = self._apply_highpass(noise, 3000.0)
        noise_env = np.exp(-3 * t)

        mixed = pin * pin_env + bell * bell_env + noise * noise_env * 0.12
        return (mixed * 0.45).astype(np.float32)

    def generate_metronome_click(
        self, freq: float = 1000, duration: float = 0.03, volume: float = 0.8
    ) -> np.ndarray:
        """メトロノームのクリック音を生成する.

        Args:
            freq: 周波数（Hz）
            duration: 音声の長さ（秒）
            volume: 音量（0.0-1.0）

        Returns:
            float32型の音声サンプル配列
        """
        t = np.linspace(0, duration, int(self._sample_rate * duration), dtype=np.float32)
        envelope = np.exp(-80 * t)
        click = np.sin(2 * np.pi * freq * t) * envelope * volume
        return click.astype(np.float32)

    def _apply_highpass(self, signal: np.ndarray, cutoff_hz: float) -> np.ndarray:
        """1次IIRハイパスフィルタ.

        Args:
            signal: 入力信号
            cutoff_hz: カットオフ周波数（Hz）

        Returns:
            フィルタ適用後の信号
        """
        rc = 1.0 / (2.0 * np.pi * cutoff_hz)
        dt = 1.0 / self._sample_rate
        alpha = rc / (rc + dt)
        out = np.zeros_like(signal)
        out[0] = signal[0]
        for i in range(1, len(signal)):
            out[i] = alpha * (out[i - 1] + signal[i] - signal[i - 1])
        return out

    def _apply_lowpass(self, signal: np.ndarray, cutoff_hz: float) -> np.ndarray:
        """1次IIRローパスフィルタ.

        Args:
            signal: 入力信号
            cutoff_hz: カットオフ周波数（Hz）

        Returns:
            フィルタ適用後の信号
        """
        rc = 1.0 / (2.0 * np.pi * cutoff_hz)
        dt = 1.0 / self._sample_rate
        alpha = dt / (rc + dt)
        out = np.zeros_like(signal)
        out[0] = signal[0]
        for i in range(1, len(signal)):
            out[i] = out[i - 1] + alpha * (signal[i] - out[i - 1])
        return out

    def _soft_clip(self, signal: np.ndarray) -> np.ndarray:
        """ソフトクリッピングで自然な歪みを加える.

        Args:
            signal: 入力信号

        Returns:
            クリッピング適用後の信号
        """
        return np.tanh(signal)

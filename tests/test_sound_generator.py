"""ドラム音源合成のユニットテスト."""

import numpy as np

from dorum_freak.audio.sound_generator import SAMPLE_RATE, DrumSoundGenerator


class TestDrumSoundGenerator:
    """DrumSoundGeneratorのテスト."""

    def setup_method(self) -> None:
        """テストデータを準備する."""
        self.generator = DrumSoundGenerator()

    def test_generate_allが全11音源を生成すること(self) -> None:
        # Arrange — generator is set up in setup_method

        # Act
        sounds = self.generator.generate_all()

        # Assert
        expected_names = {
            "kick",
            "snare",
            "hihat_closed",
            "hihat_open",
            "tom_high",
            "tom_mid",
            "tom_low",
            "crash",
            "ride",
            "metronome_down",
            "metronome_up",
        }
        assert set(sounds.keys()) == expected_names

    def test_全音源がfloat32型であること(self) -> None:
        # Arrange
        sounds = self.generator.generate_all()

        # Act & Assert
        for name, (data, sr) in sounds.items():
            assert data.dtype == np.float32, f"{name}がfloat32ではありません"

    def test_全音源のサンプルレートが44100であること(self) -> None:
        # Arrange
        sounds = self.generator.generate_all()

        # Act & Assert
        for name, (data, sr) in sounds.items():
            assert sr == SAMPLE_RATE, f"{name}のサンプルレートが{sr}です"

    def test_全音源が空でないこと(self) -> None:
        # Arrange
        sounds = self.generator.generate_all()

        # Act & Assert
        for name, (data, sr) in sounds.items():
            assert len(data) > 0, f"{name}が空です"

    def test_kickの長さが約05秒であること(self) -> None:
        # Arrange
        duration = 0.5

        # Act
        kick = self.generator.generate_kick(duration=duration)

        # Assert
        expected_samples = int(SAMPLE_RATE * duration)
        assert len(kick) == expected_samples

    def test_音源の振幅が合理的な範囲内であること(self) -> None:
        # Arrange
        sounds = self.generator.generate_all()

        # Act & Assert — each sound should be within a reasonable amplitude range
        # (not silent, and not clipping beyond 2.0 which would indicate a bug)
        for name, (data, sr) in sounds.items():
            max_amp = np.max(np.abs(data))
            assert max_amp > 0.0, f"{name}が無音です"
            assert max_amp <= 2.0, f"{name}の振幅が2.0を超えています: {max_amp}"

    def test_メトロノームクリック音が生成されること(self) -> None:
        # Arrange & Act
        click = self.generator.generate_metronome_click(freq=1000, duration=0.03)

        # Assert
        expected_samples = int(SAMPLE_RATE * 0.03)
        assert len(click) == expected_samples
        assert click.dtype == np.float32
        assert np.max(np.abs(click)) > 0.0

    def test_メトロノームのダウンビートがアップビートより大きいこと(self) -> None:
        # Arrange & Act
        down = self.generator.generate_metronome_click(freq=1000, volume=0.8)
        up = self.generator.generate_metronome_click(freq=800, volume=0.6)

        # Assert
        assert np.max(np.abs(down)) > np.max(np.abs(up))

    def test_ハイパスフィルタが低周波を減衰させること(self) -> None:
        # Arrange — 100Hzの正弦波
        t = np.linspace(0, 0.1, int(SAMPLE_RATE * 0.1), dtype=np.float32)
        low_freq = np.sin(2 * np.pi * 100 * t)

        # Act — 8000Hzカットオフでハイパス
        filtered = self.generator._apply_highpass(low_freq, 8000.0)

        # Assert — 低周波成分が大幅に減衰する
        assert np.max(np.abs(filtered)) < np.max(np.abs(low_freq)) * 0.5

    def test_タム音の周波数パラメータで異なる長さの音が生成されること(self) -> None:
        # Arrange & Act
        tom_high = self.generator.generate_tom(350, 250, duration=0.4)
        tom_low = self.generator.generate_tom(180, 100, duration=0.4)

        # Assert — 同じ長さだが異なる波形
        assert len(tom_high) == len(tom_low)
        assert not np.allclose(tom_high, tom_low)

    def test_カスタムサンプルレートで生成できること(self) -> None:
        # Arrange
        custom_rate = 22050
        gen = DrumSoundGenerator(sample_rate=custom_rate)

        # Act
        kick = gen.generate_kick(duration=0.4)

        # Assert
        assert len(kick) == int(custom_rate * 0.4)

"""チャートローダーのユニットテスト."""

import json
import tempfile

from dorum_freak.game.chart_loader import MIDI_NOTE_TO_PAD, ChartLoader
from dorum_freak.music.composer import DrumComposer


class TestChartLoaderFromDrumPattern:
    """DrumPatternからの変換テスト."""

    def test_パターンからチャートに変換できること(self) -> None:
        # Arrange
        composer = DrumComposer()
        pattern = composer.create_pattern("Test", num_steps=4, bpm=120)
        composer.add_hit("Test", 0, "kick")
        composer.add_hit("Test", 2, "snare")

        # Act
        chart = ChartLoader.from_drum_pattern(pattern)

        # Assert
        assert chart.title == "Test"
        assert chart.bpm == 120.0
        assert len(chart.notes) == 2

    def test_パターン名がタイトルになること(self) -> None:
        # Arrange
        composer = DrumComposer()
        pattern = composer.create_pattern("My Pattern", num_steps=4)

        # Act
        chart = ChartLoader.from_drum_pattern(pattern)

        # Assert
        assert chart.title == "My Pattern"

    def test_カスタムタイトルが優先されること(self) -> None:
        # Arrange
        composer = DrumComposer()
        pattern = composer.create_pattern("Original", num_steps=4)

        # Act
        chart = ChartLoader.from_drum_pattern(pattern, title="Custom")

        # Assert
        assert chart.title == "Custom"

    def test_ノートの時間がステップ間隔に基づくこと(self) -> None:
        # Arrange — at 120 BPM, steps_per_beat=4: step_duration = 60/120/4 = 0.125s
        composer = DrumComposer()
        pattern = composer.create_pattern("Test", num_steps=4, bpm=120)
        composer.add_hit("Test", 0, "kick")
        composer.add_hit("Test", 1, "snare")

        # Act
        chart = ChartLoader.from_drum_pattern(pattern)

        # Assert
        assert abs(chart.notes[0].time - 0.0) < 0.001
        assert abs(chart.notes[1].time - 0.125) < 0.001


class TestChartLoaderFromJson:
    """JSONからの読み込みテスト."""

    def test_JSONファイルから読み込めること(self) -> None:
        # Arrange
        data = {
            "title": "Test Song",
            "artist": "Test Artist",
            "bpm": 140,
            "difficulty": 7,
            "notes": [
                {"time": 0.0, "pad_name": "kick"},
                {"time": 0.5, "pad_name": "snare"},
                {"time": 1.0, "pad_name": "hihat_closed"},
            ],
        }

        # Act
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(data, f)
            f.flush()
            chart = ChartLoader.from_json(f.name)

        # Assert
        assert chart.title == "Test Song"
        assert chart.artist == "Test Artist"
        assert chart.bpm == 140.0
        assert chart.difficulty == 7
        assert len(chart.notes) == 3

    def test_duration付きノートが読み込めること(self) -> None:
        # Arrange
        data = {
            "title": "Test",
            "bpm": 120,
            "notes": [
                {"time": 0.0, "pad_name": "kick", "duration": 0.5},
            ],
        }

        # Act
        with tempfile.NamedTemporaryFile(mode="w", suffix=".json", delete=False) as f:
            json.dump(data, f)
            f.flush()
            chart = ChartLoader.from_json(f.name)

        # Assert
        assert chart.notes[0].duration == 0.5


class TestMidiNoteToPad:
    """MIDIノート逆引きマップのテスト."""

    def test_kickが36にマッピングされること(self) -> None:
        # Arrange & Act & Assert
        assert MIDI_NOTE_TO_PAD[36] == "kick"

    def test_snareが38にマッピングされること(self) -> None:
        # Arrange & Act & Assert
        assert MIDI_NOTE_TO_PAD[38] == "snare"

    def test_全マッピングが存在すること(self) -> None:
        # Arrange
        expected_notes = {36, 38, 42, 46, 48, 45, 41, 49, 51}

        # Act & Assert
        assert set(MIDI_NOTE_TO_PAD.keys()) == expected_notes

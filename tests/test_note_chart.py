"""ノートチャートのユニットテスト."""

from dorum_freak.game.note_chart import Note, NoteChart


class TestNote:
    """Noteのテスト."""

    def test_デフォルト値が正しいこと(self) -> None:
        # Arrange & Act
        note = Note(time=1.0, pad_name="kick")

        # Assert
        assert note.duration == 0.0
        assert note.hit is False


class TestNoteChart:
    """NoteChartのテスト."""

    def setup_method(self) -> None:
        """テストデータを準備する."""
        self.chart = NoteChart(
            title="Test",
            artist="Test Artist",
            bpm=120.0,
            notes=[
                Note(time=2.0, pad_name="snare"),
                Note(time=0.5, pad_name="kick"),
                Note(time=1.0, pad_name="hihat_closed"),
                Note(time=1.5, pad_name="kick"),
            ],
        )

    def test_ノートが時間順にソートされること(self) -> None:
        # Arrange — chart is set up in setup_method with unsorted notes

        # Act
        times = [n.time for n in self.chart.notes]

        # Assert
        assert times == [0.5, 1.0, 1.5, 2.0]

    def test_durationが最後のノート時刻プラス1であること(self) -> None:
        # Arrange — last note is at 2.0

        # Act & Assert
        assert self.chart.duration == 3.0

    def test_空チャートのdurationが0であること(self) -> None:
        # Arrange
        empty = NoteChart(title="Empty", artist="", bpm=120.0, notes=[])

        # Act & Assert
        assert empty.duration == 0.0

    def test_notes_in_windowが範囲内のノートを返すこと(self) -> None:
        # Arrange — notes at 0.5, 1.0, 1.5, 2.0
        # Window: current_time=1.0, before=0.5, after=0.5 → [0.5, 1.5]

        # Act
        visible = self.chart.notes_in_window(1.0, before=0.5, after=0.5)
        times = [n.time for n in visible]

        # Assert — 0.5 <= t <= 1.5 → [0.5, 1.0, 1.5]
        assert times == [0.5, 1.0, 1.5]

    def test_notes_in_windowが範囲外のノートを除外すること(self) -> None:
        # Arrange — window centered at 0.5 with no margin

        # Act
        visible = self.chart.notes_in_window(0.5, before=0.0, after=0.0)

        # Assert — only the note exactly at 0.5
        assert len(visible) == 1
        assert visible[0].time == 0.5

    def test_next_unhit_noteが最も近い未ヒットノートを返すこと(self) -> None:
        # Arrange — kick notes at 0.5 and 1.5; current_time=0.5, default window=0.15

        # Act
        note = self.chart.next_unhit_note("kick", current_time=0.5)

        # Assert
        assert note is not None
        assert note.time == 0.5

    def test_next_unhit_noteがヒット済みノートをスキップすること(self) -> None:
        # Arrange — mark kick at index 0 (time=0.5) as hit
        self.chart.notes[0].hit = True  # kick at 0.5

        # Act — use larger window to reach kick at 1.5
        note = self.chart.next_unhit_note("kick", current_time=0.5, window=2.0)

        # Assert — skips hit note at 0.5, returns unhit kick at 1.5
        assert note is not None
        assert note.time == 1.5

    def test_next_unhit_noteが範囲外でNoneを返すこと(self) -> None:
        # Arrange — current_time far beyond all notes

        # Act
        note = self.chart.next_unhit_note("kick", current_time=10.0)

        # Assert
        assert note is None

    def test_resetで全ノートのhitがFalseになること(self) -> None:
        # Arrange — mark all notes as hit
        for note in self.chart.notes:
            note.hit = True

        # Act
        self.chart.reset()

        # Assert
        assert all(not n.hit for n in self.chart.notes)

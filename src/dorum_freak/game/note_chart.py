"""ノートチャートモジュール: リズムゲームの楽曲データ構造."""

from dataclasses import dataclass, field


@dataclass
class Note:
    """1つのノートを表すデータクラス.

    Attributes:
        time: ノートのタイミング（秒）
        pad_name: 対応するドラムパッド名（DrumPadのsound_name）
        duration: ノートの長さ（秒）。通常のヒットは0
        hit: プレイ中にヒットされたかどうか
    """

    time: float
    pad_name: str
    duration: float = 0.0
    hit: bool = False


@dataclass
class NoteChart:
    """楽曲チャートを表すデータクラス.

    Attributes:
        title: 楽曲タイトル
        artist: アーティスト名
        bpm: テンポ
        notes: ノートのリスト（時間順にソート済み）
        difficulty: 難易度（1-10）
    """

    title: str
    artist: str
    bpm: float
    notes: list[Note] = field(default_factory=list)
    difficulty: int = 5

    def __post_init__(self) -> None:
        """ノートを時間順にソートする."""
        self.notes.sort(key=lambda n: n.time)

    @property
    def duration(self) -> float:
        """楽曲の長さ（秒）を返す."""
        if not self.notes:
            return 0.0
        return self.notes[-1].time + 1.0

    def notes_in_window(
        self, current_time: float, before: float = 0.5, after: float = 2.0
    ) -> list[Note]:
        """指定時間範囲内のノートを返す.

        Args:
            current_time: 現在の再生位置（秒）
            before: 現在時刻より前の範囲（秒）
            after: 現在時刻より後の範囲（秒）

        Returns:
            範囲内のノートリスト
        """
        start = current_time - before
        end = current_time + after
        return [n for n in self.notes if start <= n.time <= end]

    def next_unhit_note(
        self, pad_name: str, current_time: float, window: float = 0.15
    ) -> Note | None:
        """指定パッドの次の未ヒットノートを返す.

        Args:
            pad_name: パッド名
            current_time: 現在の時刻
            window: 検索ウィンドウ（秒）

        Returns:
            最も近い未ヒットノート。範囲内になければNone
        """
        candidates = [
            n
            for n in self.notes
            if n.pad_name == pad_name
            and not n.hit
            and abs(n.time - current_time) <= window
        ]
        if not candidates:
            return None
        return min(candidates, key=lambda n: abs(n.time - current_time))

    def reset(self) -> None:
        """全ノートのヒット状態をリセットする."""
        for note in self.notes:
            note.hit = False

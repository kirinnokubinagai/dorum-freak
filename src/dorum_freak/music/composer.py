"""音楽制作モジュール: ドラムパターンの編集と楽曲制作."""

from dataclasses import dataclass, field


@dataclass
class PatternStep:
    """パターンの1ステップを表すデータクラス."""

    active_pads: set[str] = field(default_factory=set)
    velocity: int = 127


@dataclass
class DrumPattern:
    """ドラムパターンを表すデータクラス."""

    name: str
    steps: list[PatternStep]
    bpm: int = 120
    steps_per_beat: int = 4

    @property
    def total_steps(self) -> int:
        """パターンの総ステップ数を返す."""
        return len(self.steps)


class DrumComposer:
    """ドラムパターンを組み合わせて楽曲を制作する."""

    def __init__(self) -> None:
        """コンポーザーを初期化する."""
        self._patterns: dict[str, DrumPattern] = {}
        self._arrangement: list[str] = []

    def create_pattern(
        self, name: str, num_steps: int = 16, bpm: int = 120
    ) -> DrumPattern:
        """新しいドラムパターンを作成する.

        Args:
            name: パターン名
            num_steps: ステップ数（デフォルト: 16）
            bpm: テンポ（デフォルト: 120）

        Returns:
            作成されたドラムパターン
        """
        pattern = DrumPattern(
            name=name,
            steps=[PatternStep() for _ in range(num_steps)],
            bpm=bpm,
        )
        self._patterns[name] = pattern
        return pattern

    def add_hit(self, pattern_name: str, step: int, pad_name: str) -> None:
        """パターンの指定ステップにヒットを追加する.

        Args:
            pattern_name: パターン名
            step: ステップ番号（0始まり）
            pad_name: パッド名
        """
        if pattern_name not in self._patterns:
            return

        pattern = self._patterns[pattern_name]
        if 0 <= step < pattern.total_steps:
            pattern.steps[step].active_pads.add(pad_name)

    def set_arrangement(self, pattern_names: list[str]) -> None:
        """楽曲のアレンジメントを設定する.

        Args:
            pattern_names: パターン名の順序リスト
        """
        self._arrangement = [
            name for name in pattern_names if name in self._patterns
        ]

    @property
    def patterns(self) -> dict[str, DrumPattern]:
        """登録されたパターンの辞書を返す."""
        return self._patterns

    @property
    def arrangement(self) -> list[str]:
        """アレンジメントのパターン名リストを返す."""
        return self._arrangement

"""スコアリングモジュール: タイミング判定とスコア管理."""

from dataclasses import dataclass, field
from enum import Enum


class TimingJudgment(Enum):
    """タイミング判定の種類."""

    PERFECT = "PERFECT"
    GREAT = "GREAT"
    GOOD = "GOOD"
    MISS = "MISS"


# Timing windows in seconds
TIMING_WINDOWS: dict[TimingJudgment, float] = {
    TimingJudgment.PERFECT: 0.025,  # ±25ms
    TimingJudgment.GREAT: 0.050,  # ±50ms
    TimingJudgment.GOOD: 0.100,  # ±100ms
}

# Score multipliers
JUDGMENT_SCORES: dict[TimingJudgment, int] = {
    TimingJudgment.PERFECT: 1000,
    TimingJudgment.GREAT: 500,
    TimingJudgment.GOOD: 200,
    TimingJudgment.MISS: 0,
}

# Colors for display (BGR format for OpenCV)
JUDGMENT_COLORS: dict[TimingJudgment, tuple[int, int, int]] = {
    TimingJudgment.PERFECT: (0, 255, 255),  # Yellow
    TimingJudgment.GREAT: (0, 255, 0),  # Green
    TimingJudgment.GOOD: (255, 165, 0),  # Blue-ish
    TimingJudgment.MISS: (0, 0, 255),  # Red
}


@dataclass
class GameScore:
    """ゲームスコアを表すデータクラス."""

    total_score: int = 0
    combo: int = 0
    max_combo: int = 0
    judgments: dict[TimingJudgment, int] = field(
        default_factory=lambda: {
            TimingJudgment.PERFECT: 0,
            TimingJudgment.GREAT: 0,
            TimingJudgment.GOOD: 0,
            TimingJudgment.MISS: 0,
        }
    )
    total_notes: int = 0

    @property
    def accuracy(self) -> float:
        """判定精度をパーセンテージで返す."""
        if self.total_notes == 0:
            return 0.0
        hit_notes = (
            self.judgments[TimingJudgment.PERFECT]
            + self.judgments[TimingJudgment.GREAT]
            + self.judgments[TimingJudgment.GOOD]
        )
        return (hit_notes / self.total_notes) * 100.0

    @property
    def rank(self) -> str:
        """スコアに基づくランクを返す."""
        acc = self.accuracy
        if acc >= 95:
            return "S"
        if acc >= 85:
            return "A"
        if acc >= 70:
            return "B"
        if acc >= 50:
            return "C"
        return "D"


class ScoreTracker:
    """リアルタイムスコア追跡クラス."""

    def __init__(self, total_notes: int) -> None:
        """スコアトラッカーを初期化する.

        Args:
            total_notes: チャートの総ノート数
        """
        self._score = GameScore(total_notes=total_notes)
        self._last_judgment: TimingJudgment | None = None
        self._last_judgment_time: float = 0.0

    def judge_hit(self, time_diff: float) -> TimingJudgment:
        """ヒットのタイミングを判定する.

        Args:
            time_diff: ノートの正確な時刻との差（絶対値、秒）

        Returns:
            タイミング判定結果
        """
        abs_diff = abs(time_diff)

        for judgment, window in TIMING_WINDOWS.items():
            if abs_diff <= window:
                self._apply_judgment(judgment)
                return judgment

        self._apply_judgment(TimingJudgment.MISS)
        return TimingJudgment.MISS

    def record_miss(self) -> None:
        """ミスを記録する（ノートを逃した場合）."""
        self._apply_judgment(TimingJudgment.MISS)

    def _apply_judgment(self, judgment: TimingJudgment) -> None:
        """判定結果をスコアに反映する."""
        self._score.judgments[judgment] += 1
        self._last_judgment = judgment

        if judgment == TimingJudgment.MISS:
            self._score.combo = 0
        else:
            self._score.combo += 1
            self._score.max_combo = max(self._score.max_combo, self._score.combo)
            # Combo bonus: 10% per 10 combo, max 100%
            combo_multiplier = 1.0 + min(self._score.combo // 10, 10) * 0.1
            self._score.total_score += int(JUDGMENT_SCORES[judgment] * combo_multiplier)

    @property
    def score(self) -> GameScore:
        """現在のスコアを返す."""
        return self._score

    @property
    def last_judgment(self) -> TimingJudgment | None:
        """最後の判定結果を返す."""
        return self._last_judgment

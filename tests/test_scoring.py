"""スコアリングのユニットテスト."""

from dorum_freak.game.scoring import (
    GameScore,
    ScoreTracker,
    TimingJudgment,
)


class TestTimingJudgment:
    """タイミング判定のテスト."""

    def test_25ms以内がPERFECTであること(self) -> None:
        # Arrange
        tracker = ScoreTracker(total_notes=10)

        # Act
        result = tracker.judge_hit(0.020)

        # Assert
        assert result == TimingJudgment.PERFECT

    def test_50ms以内がGREATであること(self) -> None:
        # Arrange
        tracker = ScoreTracker(total_notes=10)

        # Act
        result = tracker.judge_hit(0.040)

        # Assert
        assert result == TimingJudgment.GREAT

    def test_100ms以内がGOODであること(self) -> None:
        # Arrange
        tracker = ScoreTracker(total_notes=10)

        # Act
        result = tracker.judge_hit(0.080)

        # Assert
        assert result == TimingJudgment.GOOD

    def test_100ms超がMISSであること(self) -> None:
        # Arrange
        tracker = ScoreTracker(total_notes=10)

        # Act
        result = tracker.judge_hit(0.150)

        # Assert
        assert result == TimingJudgment.MISS

    def test_境界値25msがPERFECTであること(self) -> None:
        # Arrange
        tracker = ScoreTracker(total_notes=10)

        # Act
        result = tracker.judge_hit(0.025)

        # Assert
        assert result == TimingJudgment.PERFECT

    def test_境界値100msがGOODであること(self) -> None:
        # Arrange
        tracker = ScoreTracker(total_notes=10)

        # Act
        result = tracker.judge_hit(0.100)

        # Assert
        assert result == TimingJudgment.GOOD

    def test_負の時間差でも正しく判定されること(self) -> None:
        # Arrange — negative diff means hit was early
        tracker = ScoreTracker(total_notes=10)

        # Act
        result = tracker.judge_hit(-0.020)

        # Assert — abs(-0.020) = 0.020 <= 0.025, so PERFECT
        assert result == TimingJudgment.PERFECT


class TestScoreTracker:
    """ScoreTrackerのテスト."""

    def test_PERFECTヒットでスコアが加算されること(self) -> None:
        # Arrange
        tracker = ScoreTracker(total_notes=10)

        # Act
        tracker.judge_hit(0.010)

        # Assert — combo=1 (<10), so multiplier=1.0, score=1000*1.0=1000
        assert tracker.score.total_score == 1000
        assert tracker.score.combo == 1

    def test_コンボが連続ヒットで増加すること(self) -> None:
        # Arrange
        tracker = ScoreTracker(total_notes=10)

        # Act
        tracker.judge_hit(0.010)
        tracker.judge_hit(0.010)
        tracker.judge_hit(0.010)

        # Assert
        assert tracker.score.combo == 3

    def test_MISSでコンボがリセットされること(self) -> None:
        # Arrange
        tracker = ScoreTracker(total_notes=10)
        tracker.judge_hit(0.010)
        tracker.judge_hit(0.010)

        # Act
        tracker.record_miss()

        # Assert
        assert tracker.score.combo == 0
        assert tracker.score.max_combo == 2

    def test_max_comboが最大値を保持すること(self) -> None:
        # Arrange
        tracker = ScoreTracker(total_notes=10)
        for _ in range(5):
            tracker.judge_hit(0.010)
        tracker.record_miss()

        # Act
        for _ in range(3):
            tracker.judge_hit(0.010)

        # Assert
        assert tracker.score.max_combo == 5
        assert tracker.score.combo == 3

    def test_判定回数が正しく記録されること(self) -> None:
        # Arrange
        tracker = ScoreTracker(total_notes=4)

        # Act
        tracker.judge_hit(0.010)  # PERFECT
        tracker.judge_hit(0.040)  # GREAT
        tracker.judge_hit(0.080)  # GOOD
        tracker.record_miss()  # MISS

        # Assert
        assert tracker.score.judgments[TimingJudgment.PERFECT] == 1
        assert tracker.score.judgments[TimingJudgment.GREAT] == 1
        assert tracker.score.judgments[TimingJudgment.GOOD] == 1
        assert tracker.score.judgments[TimingJudgment.MISS] == 1

    def test_last_judgmentが最後の判定を返すこと(self) -> None:
        # Arrange
        tracker = ScoreTracker(total_notes=10)

        # Act & Assert — initially None
        assert tracker.last_judgment is None

        tracker.judge_hit(0.010)

        # Assert — last judgment is PERFECT
        assert tracker.last_judgment == TimingJudgment.PERFECT


class TestGameScore:
    """GameScoreのテスト."""

    def test_全ヒット時の精度が100パーセントであること(self) -> None:
        # Arrange
        score = GameScore(total_notes=3)
        score.judgments[TimingJudgment.PERFECT] = 3

        # Act & Assert
        assert score.accuracy == 100.0

    def test_ノートなし時の精度が0であること(self) -> None:
        # Arrange
        score = GameScore(total_notes=0)

        # Act & Assert
        assert score.accuracy == 0.0

    def test_95パーセント以上でSランクであること(self) -> None:
        # Arrange — 96 PERFECT + 4 MISS = 96% accuracy
        score = GameScore(total_notes=100)
        score.judgments[TimingJudgment.PERFECT] = 96
        score.judgments[TimingJudgment.MISS] = 4

        # Act & Assert
        assert score.rank == "S"

    def test_50パーセント未満でDランクであること(self) -> None:
        # Arrange — 40 PERFECT + 60 MISS = 40% accuracy
        score = GameScore(total_notes=100)
        score.judgments[TimingJudgment.PERFECT] = 40
        score.judgments[TimingJudgment.MISS] = 60

        # Act & Assert
        assert score.rank == "D"

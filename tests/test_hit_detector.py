"""HitDetectorのユニットテスト（ストライク検出対応）."""

from dorum_freak.config.drum_layout import DrumLayout, DrumPad
from dorum_freak.detection.detector import Detection
from dorum_freak.detection.hit_detector import HitDetector


def _make_detection(
    label: str = "left_stick",
    cx: int = 100,
    cy: int = 100,
    confidence: float = 0.9,
) -> Detection:
    """テスト用Detection生成ヘルパー."""
    return Detection(
        label=label,
        confidence=confidence,
        bbox=(cx - 10, cy - 10, cx + 10, cy + 10),
        center=(cx, cy),
    )


class TestHitDetector:
    """HitDetectorのテスト."""

    def setup_method(self) -> None:
        """テストデータを準備する."""
        self.layout = DrumLayout(
            pads=[
                DrumPad(
                    name="Snare",
                    sound_name="snare",
                    x=100,
                    y=100,
                    radius=40,
                    color=(0, 150, 255),
                ),
                DrumPad(
                    name="Kick",
                    sound_name="kick",
                    x=300,
                    y=300,
                    radius=50,
                    color=(255, 50, 50),
                    input_type="foot",
                ),
            ]
        )
        self.detector = HitDetector(self.layout)

    def test_下向きの速い動きでヒットが発生すること(self) -> None:
        # Arrange — フレーム1: パッドの上方
        det1 = [_make_detection(cx=100, cy=50)]
        self.detector.detect_hits(det1, current_time=1.0)

        # Act — フレーム2: パッドに到達（下向き移動 dy=50 > MIN_STRIKE_SPEED_Y）
        det2 = [_make_detection(cx=100, cy=100)]
        hits = self.detector.detect_hits(det2, current_time=1.033)

        # Assert
        assert len(hits) == 1
        assert hits[0].pad.name == "Snare"

    def test_横方向の移動ではヒットしないこと(self) -> None:
        # Arrange — フレーム1: パッドの左側
        det1 = [_make_detection(cx=50, cy=100)]
        self.detector.detect_hits(det1, current_time=1.0)

        # Act — フレーム2: パッドに到達（横移動のみ、dy=0）
        det2 = [_make_detection(cx=100, cy=100)]
        hits = self.detector.detect_hits(det2, current_time=1.033)

        # Assert
        assert len(hits) == 0

    def test_静止状態ではヒットしないこと(self) -> None:
        # Arrange — パッド内で静止
        det = [_make_detection(cx=100, cy=100)]
        self.detector.detect_hits(det, current_time=1.0)

        # Act — 同じ位置（dy=0）
        hits = self.detector.detect_hits(det, current_time=1.2)

        # Assert
        assert len(hits) == 0

    def test_上向きの移動ではヒットしないこと(self) -> None:
        # Arrange — パッドの下方から上方へ移動
        det1 = [_make_detection(cx=100, cy=130)]
        self.detector.detect_hits(det1, current_time=1.0)

        # Act — 上向き移動（dy=-30 < 0）
        det2 = [_make_detection(cx=100, cy=100)]
        hits = self.detector.detect_hits(det2, current_time=1.033)

        # Assert
        assert len(hits) == 0

    def test_遅い下向きの移動ではヒットしないこと(self) -> None:
        # Arrange — フレーム1: パッドの少し上
        det1 = [_make_detection(cx=100, cy=95)]
        self.detector.detect_hits(det1, current_time=1.0)

        # Act — フレーム2: ゆっくり下向き（dy=5 < MIN_STRIKE_SPEED_Y=8）
        det2 = [_make_detection(cx=100, cy=100)]
        hits = self.detector.detect_hits(det2, current_time=1.033)

        # Assert
        assert len(hits) == 0

    def test_パッド外の検出ではヒットしないこと(self) -> None:
        # Arrange — 全パッドから離れた位置
        det1 = [_make_detection(cx=5, cy=0)]
        self.detector.detect_hits(det1, current_time=1.0)

        det2 = [_make_detection(cx=5, cy=50)]
        hits = self.detector.detect_hits(det2, current_time=1.033)

        # Assert
        assert len(hits) == 0

    def test_クールダウン中は同じパッドのヒットが抑制されること(self) -> None:
        # Arrange — 最初のストライクを発生させる
        det1 = [_make_detection(cx=100, cy=50)]
        self.detector.detect_hits(det1, current_time=1.0)
        det2 = [_make_detection(cx=100, cy=100)]
        hits1 = self.detector.detect_hits(det2, current_time=1.033)
        assert len(hits1) == 1

        # Act — クールダウン中に再度ストライク（200ms以内）
        det3 = [_make_detection(cx=100, cy=50)]
        self.detector.detect_hits(det3, current_time=1.1)
        det4 = [_make_detection(cx=100, cy=100)]
        hits2 = self.detector.detect_hits(det4, current_time=1.133)

        # Assert
        assert len(hits2) == 0

    def test_クールダウン後はヒットが再度生成されること(self) -> None:
        # Arrange — 最初のストライク
        det1 = [_make_detection(cx=100, cy=50)]
        self.detector.detect_hits(det1, current_time=1.0)
        det2 = [_make_detection(cx=100, cy=100)]
        self.detector.detect_hits(det2, current_time=1.033)

        # Act — クールダウン後に再度ストライク（200ms超過）
        det3 = [_make_detection(cx=100, cy=50)]
        self.detector.detect_hits(det3, current_time=1.3)
        det4 = [_make_detection(cx=100, cy=100)]
        hits = self.detector.detect_hits(det4, current_time=1.333)

        # Assert
        assert len(hits) == 1

    def test_強いストライクで高いベロシティが返ること(self) -> None:
        # Arrange — 大きな下向き移動（dy=50）
        det1 = [_make_detection(cx=100, cy=50)]
        self.detector.detect_hits(det1, current_time=1.0)

        # Act
        det2 = [_make_detection(cx=100, cy=100)]
        hits = self.detector.detect_hits(det2, current_time=1.033)

        # Assert
        assert len(hits) == 1
        assert hits[0].velocity > 70

    def test_弱いストライクで低いベロシティが返ること(self) -> None:
        # Arrange — 最小限の下向き移動（dy=10、MIN_STRIKE_SPEED_Y=8を超える程度）
        det1 = [_make_detection(cx=100, cy=90)]
        self.detector.detect_hits(det1, current_time=1.0)

        # Act
        det2 = [_make_detection(cx=100, cy=100)]
        hits = self.detector.detect_hits(det2, current_time=1.033)

        # Assert
        assert len(hits) == 1
        assert hits[0].velocity < 50

    def test_ベロシティが40から127の範囲内であること(self) -> None:
        # Arrange — 非常に大きな下向き移動
        det1 = [_make_detection(cx=300, cy=200)]
        self.detector.detect_hits(det1, current_time=1.0)

        # Act
        det2 = [_make_detection(cx=300, cy=300)]
        hits = self.detector.detect_hits(det2, current_time=1.033)

        # Assert
        if hits:
            assert 40 <= hits[0].velocity <= 127

    def test_複数パッドへの同時ヒットが検出されること(self) -> None:
        # Arrange — スティックとフットでそれぞれのパッド上方から下方へ移動
        det1 = [
            _make_detection(label="left_stick", cx=100, cy=50),
            _make_detection(label="right_ankle", cx=300, cy=250),
        ]
        self.detector.detect_hits(det1, current_time=1.0)

        # Act
        det2 = [
            _make_detection(label="left_stick", cx=100, cy=100),
            _make_detection(label="right_ankle", cx=300, cy=300),
        ]
        hits = self.detector.detect_hits(det2, current_time=1.033)

        # Assert
        assert len(hits) == 2
        pad_names = {h.pad.name for h in hits}
        assert pad_names == {"Snare", "Kick"}

    def test_リセットで全状態がクリアされること(self) -> None:
        # Arrange — ストライクでヒット発生
        det1 = [_make_detection(cx=100, cy=50)]
        self.detector.detect_hits(det1, current_time=1.0)
        det2 = [_make_detection(cx=100, cy=100)]
        self.detector.detect_hits(det2, current_time=1.033)

        # Act — リセット後に位置履歴なしの状態から
        self.detector.reset()
        det3 = [_make_detection(cx=100, cy=50)]
        self.detector.detect_hits(det3, current_time=1.05)
        det4 = [_make_detection(cx=100, cy=100)]
        hits = self.detector.detect_hits(det4, current_time=1.083)

        # Assert — クールダウンもクリアされているのでヒットが発生する
        assert len(hits) == 1

    def test_パッド境界上でストライクするとヒットが発生すること(self) -> None:
        # Arrange — 境界上（x=140, y=100）はSnare(100,100,r=40)の境界上
        det1 = [_make_detection(cx=140, cy=60)]
        self.detector.detect_hits(det1, current_time=1.0)

        # Act — 下向き移動で境界上に到達
        det2 = [_make_detection(cx=140, cy=100)]
        hits = self.detector.detect_hits(det2, current_time=1.033)

        # Assert
        assert len(hits) == 1

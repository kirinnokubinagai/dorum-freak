"""リズムゲームモード: ドラムマニア風リズムゲーム."""

from __future__ import annotations

import time
from enum import Enum
from typing import TYPE_CHECKING

import cv2
import numpy as np

from dorum_freak.game.note_chart import NoteChart
from dorum_freak.game.note_renderer import NoteRenderer
from dorum_freak.game.scoring import (
    JUDGMENT_COLORS,
    ScoreTracker,
    TimingJudgment,
)

if TYPE_CHECKING:
    from dorum_freak.audio.player import DrumSoundPlayer
    from dorum_freak.config.drum_layout import DrumLayout
    from dorum_freak.detection.hit_detector import HitEvent


class RhythmGameState(Enum):
    """リズムゲームの状態."""

    READY = "READY"
    PLAYING = "PLAYING"
    FINISHED = "FINISHED"


class RhythmGameMode:
    """ドラムマニア風リズムゲームモード.

    ノートが上から流れてきて、判定ラインでタイミングよく
    ドラムパッドを叩くリズムゲーム。
    """

    MISS_WINDOW = 0.15  # Notes older than this are auto-missed (seconds)
    COUNTDOWN_SECONDS = 3.0

    def __init__(
        self,
        player: DrumSoundPlayer,
        layout: DrumLayout,
        charts: list[NoteChart],
        screen_width: int = 640,
        screen_height: int = 480,
    ) -> None:
        """リズムゲームモードを初期化する.

        Args:
            player: ドラム音再生プレーヤー
            layout: ドラムセットの配置情報
            charts: 利用可能なチャートリスト
            screen_width: 画面幅
            screen_height: 画面高さ
        """
        self._player = player
        self._layout = layout
        self._charts = charts
        self._current_chart_idx = 0

        self._renderer = NoteRenderer(layout, screen_width, screen_height)
        self._score_tracker: ScoreTracker | None = None
        self._state = RhythmGameState.READY
        self._start_time = 0.0
        self._play_time = 0.0
        self._last_judgment_time = 0.0

    @property
    def current_chart(self) -> NoteChart:
        """現在のチャートを返す."""
        return self._charts[self._current_chart_idx]

    def on_enter(self) -> None:
        """モード開始."""
        self._state = RhythmGameState.READY

    def on_exit(self) -> None:
        """モード終了."""
        self._state = RhythmGameState.READY
        self.current_chart.reset()

    def update(self, hits: list[HitEvent], current_time: float) -> None:
        """フレームごとの更新.

        Args:
            hits: 検出されたヒットイベント
            current_time: 現在の時刻
        """
        if self._state == RhythmGameState.READY:
            return

        if self._state == RhythmGameState.FINISHED:
            return

        # PLAYING state
        self._play_time = current_time - self._start_time

        # Process hits
        for hit in hits:
            self._process_hit(hit)

        # Check for missed notes
        self._check_misses()

        # Check if chart is complete
        if self._play_time > self.current_chart.duration + 1.0:
            self._state = RhythmGameState.FINISHED

    def _process_hit(self, hit: HitEvent) -> None:
        """ヒットイベントを判定処理する.

        Args:
            hit: ヒットイベント
        """
        if self._score_tracker is None:
            return

        chart = self.current_chart
        note = chart.next_unhit_note(hit.pad.sound_name, self._play_time)

        # Always play the sound
        self._player.play(hit.pad.sound_name, hit.velocity)

        if note is None:
            return

        time_diff = abs(note.time - self._play_time)
        self._score_tracker.judge_hit(time_diff)
        note.hit = True
        self._last_judgment_time = self._play_time

    def _check_misses(self) -> None:
        """通過したノートをミス判定する."""
        if self._score_tracker is None:
            return

        for note in self.current_chart.notes:
            if note.hit:
                continue
            if note.time < self._play_time - self.MISS_WINDOW:
                note.hit = True
                self._score_tracker.record_miss()

    def start_game(self) -> None:
        """ゲームプレイを開始する."""
        self.current_chart.reset()
        self._score_tracker = ScoreTracker(len(self.current_chart.notes))
        self._start_time = time.time()
        self._play_time = 0.0
        self._state = RhythmGameState.PLAYING

    def select_next_chart(self) -> None:
        """次のチャートを選択する."""
        self._current_chart_idx = (self._current_chart_idx + 1) % len(self._charts)

    def render(self, frame: np.ndarray) -> np.ndarray:
        """リズムゲームモードの描画.

        Args:
            frame: 描画対象のフレーム

        Returns:
            描画後のフレーム
        """
        if self._state == RhythmGameState.READY:
            return self._render_ready(frame)

        if self._state == RhythmGameState.FINISHED:
            return self._render_results(frame)

        # PLAYING state
        last_j = self._score_tracker.last_judgment if self._score_tracker else None
        frame = self._renderer.render(
            frame,
            self.current_chart,
            self._play_time,
            last_judgment=last_j,
            last_judgment_time=self._last_judgment_time,
        )
        frame = self._render_score_hud(frame)
        return frame

    def _render_ready(self, frame: np.ndarray) -> np.ndarray:
        """準備画面を描画する."""
        h, w = frame.shape[:2]
        chart = self.current_chart

        # Title
        cv2.putText(
            frame,
            "RHYTHM GAME",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.8,
            (255, 100, 0),
            2,
        )

        # Chart info
        cv2.putText(
            frame,
            f"Song: {chart.title}",
            (10, 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            1,
        )
        cv2.putText(
            frame,
            f"BPM: {chart.bpm:.0f}  Notes: {len(chart.notes)}"
            f"  Diff: {chart.difficulty}",
            (10, 100),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (200, 200, 200),
            1,
        )

        # Controls
        cv2.putText(
            frame,
            "SPACE: Start  N: Next Chart  M: Back to FreePlay",
            (10, h - 40),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            (150, 150, 150),
            1,
        )

        return frame

    def _render_score_hud(self, frame: np.ndarray) -> np.ndarray:
        """スコアHUDを描画する."""
        if self._score_tracker is None:
            return frame

        score = self._score_tracker.score

        # Score display (top-left area)
        cv2.putText(
            frame,
            f"Score: {score.total_score}",
            (10, 30),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (255, 255, 255),
            1,
        )
        cv2.putText(
            frame,
            f"Combo: {score.combo}",
            (10, 55),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (0, 255, 255) if score.combo >= 10 else (200, 200, 200),
            1,
        )

        return frame

    def _render_results(self, frame: np.ndarray) -> np.ndarray:
        """リザルト画面を描画する."""
        if self._score_tracker is None:
            return frame

        h, w = frame.shape[:2]
        score = self._score_tracker.score

        # Dark overlay
        overlay = frame.copy()
        cv2.rectangle(overlay, (50, 50), (w - 50, h - 50), (0, 0, 0), -1)
        frame = cv2.addWeighted(overlay, 0.8, frame, 0.2, 0)

        # Title
        cv2.putText(
            frame,
            "RESULTS",
            (w // 2 - 70, 100),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.2,
            (255, 255, 255),
            2,
        )

        # Chart name
        cv2.putText(
            frame,
            self.current_chart.title,
            (80, 140),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (200, 200, 200),
            1,
        )

        # Score
        cv2.putText(
            frame,
            f"Score: {score.total_score}",
            (80, 180),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.7,
            (255, 255, 255),
            2,
        )

        # Rank
        rank_color = {
            "S": (0, 255, 255),
            "A": (0, 255, 0),
            "B": (255, 200, 0),
            "C": (0, 165, 255),
            "D": (0, 0, 255),
        }.get(score.rank, (255, 255, 255))
        cv2.putText(
            frame,
            f"Rank: {score.rank}",
            (w - 200, 180),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.0,
            rank_color,
            2,
        )

        # Judgments
        y = 220
        for judgment in TimingJudgment:
            count = score.judgments[judgment]
            color = JUDGMENT_COLORS[judgment]
            cv2.putText(
                frame,
                f"{judgment.value}: {count}",
                (80, y),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.5,
                color,
                1,
            )
            y += 25

        # Stats
        cv2.putText(
            frame,
            f"Max Combo: {score.max_combo}  Accuracy: {score.accuracy:.1f}%",
            (80, y + 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.5,
            (200, 200, 200),
            1,
        )

        # Controls
        cv2.putText(
            frame,
            "SPACE: Retry  N: Next Chart  M: Back to FreePlay",
            (80, h - 70),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.45,
            (150, 150, 150),
            1,
        )

        return frame

    def get_state(self) -> dict:
        """JSON直列化可能なモード状態を返す."""
        chart = self.current_chart
        score_data = None
        if self._score_tracker is not None:
            s = self._score_tracker.score
            score_data = {
                "total_score": s.total_score,
                "combo": s.combo,
                "max_combo": s.max_combo,
                "accuracy": s.accuracy,
                "rank": s.rank,
                "judgments": {j.value: c for j, c in s.judgments.items()},
                "last_judgment": (
                    self._score_tracker.last_judgment.value
                    if self._score_tracker.last_judgment
                    else None
                ),
            }

        notes_window = []
        if self._state == RhythmGameState.PLAYING:
            for n in chart.notes_in_window(self._play_time, before=0.5, after=2.0):
                notes_window.append(
                    {
                        "time": n.time,
                        "pad_name": n.pad_name,
                        "hit": n.hit,
                    }
                )

        return {
            "mode": "rhythm_game",
            "state": self._state.value,
            "play_time": self._play_time,
            "chart_info": {
                "title": chart.title,
                "artist": chart.artist,
                "bpm": chart.bpm,
                "difficulty": chart.difficulty,
                "total_notes": len(chart.notes),
                "duration": chart.duration,
            },
            "score": score_data,
            "notes_in_window": notes_window,
        }

"""チャートローダーモジュール: 各種フォーマットからノートチャートを読み込む."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING

import mido

from dorum_freak.game.note_chart import Note, NoteChart
from dorum_freak.recording.recorder import DrumRecorder

if TYPE_CHECKING:
    from dorum_freak.music.composer import DrumPattern


# MIDI note -> pad_name (reverse of DrumRecorder.DRUM_MIDI_MAP)
MIDI_NOTE_TO_PAD: dict[int, str] = {v: k for k, v in DrumRecorder.DRUM_MIDI_MAP.items()}


class ChartLoader:
    """各種フォーマットからNoteChartを読み込むローダー."""

    @staticmethod
    def from_midi(
        midi_path: str | Path,
        title: str = "Unknown",
        artist: str = "Unknown",
        difficulty: int = 5,
    ) -> NoteChart:
        """MIDIファイルからチャートを読み込む.

        Args:
            midi_path: MIDIファイルのパス
            title: 楽曲タイトル
            artist: アーティスト名
            difficulty: 難易度

        Returns:
            読み込まれたノートチャート
        """
        mid = mido.MidiFile(str(midi_path))
        notes: list[Note] = []
        bpm = 120.0
        current_time = 0.0
        ticks_per_beat = mid.ticks_per_beat

        for track in mid.tracks:
            current_time = 0.0
            for msg in track:
                current_time += mido.tick2second(
                    msg.time, ticks_per_beat, mido.bpm2tempo(bpm)
                )

                if msg.type == "set_tempo":
                    bpm = mido.tempo2bpm(msg.tempo)

                if msg.type == "note_on" and msg.velocity > 0:
                    pad_name = MIDI_NOTE_TO_PAD.get(msg.note)
                    if pad_name:
                        notes.append(Note(time=current_time, pad_name=pad_name))

        return NoteChart(
            title=title,
            artist=artist,
            bpm=bpm,
            notes=notes,
            difficulty=difficulty,
        )

    @staticmethod
    def from_drum_pattern(
        pattern: DrumPattern,
        title: str | None = None,
        artist: str = "dorum-freak",
        difficulty: int = 3,
    ) -> NoteChart:
        """DrumPatternからチャートを変換する.

        Args:
            pattern: ドラムパターン
            title: 楽曲タイトル（Noneの場合はパターン名）
            artist: アーティスト名
            difficulty: 難易度

        Returns:
            変換されたノートチャート
        """
        notes: list[Note] = []
        seconds_per_step = 60.0 / pattern.bpm / pattern.steps_per_beat

        for step_idx, step in enumerate(pattern.steps):
            time = step_idx * seconds_per_step
            for pad_name in step.active_pads:
                notes.append(Note(time=time, pad_name=pad_name))

        return NoteChart(
            title=title or pattern.name,
            artist=artist,
            bpm=float(pattern.bpm),
            notes=notes,
            difficulty=difficulty,
        )

    @staticmethod
    def from_json(json_path: str | Path) -> NoteChart:
        """JSONファイルからチャートを読み込む.

        JSON format:
        {
            "title": "Song Name",
            "artist": "Artist",
            "bpm": 120,
            "difficulty": 5,
            "notes": [
                {"time": 0.0, "pad_name": "kick"},
                {"time": 0.5, "pad_name": "snare"},
                ...
            ]
        }

        Args:
            json_path: JSONファイルのパス

        Returns:
            読み込まれたノートチャート
        """
        with Path(json_path).open() as f:
            data = json.load(f)

        notes = [
            Note(
                time=n["time"],
                pad_name=n["pad_name"],
                duration=n.get("duration", 0.0),
            )
            for n in data["notes"]
        ]

        return NoteChart(
            title=data["title"],
            artist=data.get("artist", "Unknown"),
            bpm=float(data["bpm"]),
            notes=notes,
            difficulty=data.get("difficulty", 5),
        )

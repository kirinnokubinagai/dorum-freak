"""演奏録音モジュール: リアルタイム録音とMIDI/WAV出力."""

import time
from dataclasses import dataclass, field
from pathlib import Path

import mido


@dataclass
class DrumHit:
    """ドラムヒットイベントを表すデータクラス."""

    timestamp: float
    pad_name: str
    velocity: int = 127


@dataclass
class Recording:
    """録音データを表すデータクラス."""

    hits: list[DrumHit] = field(default_factory=list)
    start_time: float = 0.0
    is_recording: bool = False


class DrumRecorder:
    """演奏をリアルタイムで録音し、MIDI/WAVに出力する."""

    DRUM_MIDI_MAP: dict[str, int] = {
        "kick": 36,
        "snare": 38,
        "hihat_closed": 42,
        "hihat_open": 46,
        "tom_high": 48,
        "tom_mid": 45,
        "tom_low": 41,
        "crash": 49,
        "ride": 51,
    }

    def __init__(self) -> None:
        """レコーダーを初期化する."""
        self._recording = Recording()

    def start(self) -> None:
        """録音を開始する."""
        self._recording = Recording(
            start_time=time.time(),
            is_recording=True,
        )

    def stop(self) -> None:
        """録音を停止する."""
        self._recording.is_recording = False

    def record_hit(self, pad_name: str, velocity: int = 127) -> None:
        """ドラムヒットを記録する.

        Args:
            pad_name: ヒットしたパッドの名前
            velocity: ヒットの強さ（0-127）
        """
        if not self._recording.is_recording:
            return

        elapsed = time.time() - self._recording.start_time
        self._recording.hits.append(
            DrumHit(timestamp=elapsed, pad_name=pad_name, velocity=velocity)
        )

    def export_midi(self, output_path: str | Path) -> None:
        """録音データをMIDIファイルに出力する.

        Args:
            output_path: 出力先ファイルパス
        """
        mid = mido.MidiFile()
        track = mido.MidiTrack()
        mid.tracks.append(track)

        track.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(120)))

        prev_tick = 0
        ticks_per_beat = mid.ticks_per_beat

        for hit in sorted(self._recording.hits, key=lambda h: h.timestamp):
            tick = int(hit.timestamp * 2 * ticks_per_beat)
            delta = tick - prev_tick
            note = self.DRUM_MIDI_MAP.get(hit.pad_name, 38)

            track.append(
                mido.Message(
                    "note_on",
                    channel=9,
                    note=note,
                    velocity=hit.velocity,
                    time=delta,
                )
            )
            track.append(
                mido.Message(
                    "note_off",
                    channel=9,
                    note=note,
                    velocity=0,
                    time=ticks_per_beat // 4,
                )
            )
            prev_tick = tick + ticks_per_beat // 4

        mid.save(str(output_path))

    @property
    def hits(self) -> list[DrumHit]:
        """記録されたヒットのリストを返す."""
        return self._recording.hits

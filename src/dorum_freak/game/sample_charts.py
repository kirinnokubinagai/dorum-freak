"""サンプルチャートモジュール: 練習用の組み込みチャートを提供する."""

from dorum_freak.game.chart_loader import ChartLoader
from dorum_freak.game.note_chart import NoteChart
from dorum_freak.music.composer import DrumComposer


def create_basic_rock_beat() -> NoteChart:
    """基本8ビートのロックパターンを作成する.

    パターン: HiHat 8分音符 + Kick 1,3拍 + Snare 2,4拍

    Returns:
        基本ロックビートのチャート
    """
    composer = DrumComposer()
    pattern = composer.create_pattern("Basic Rock", num_steps=16, bpm=120)

    # HiHat on every 8th note
    for i in range(0, 16, 2):
        composer.add_hit("Basic Rock", i, "hihat_closed")

    # Kick on beats 1 and 3
    composer.add_hit("Basic Rock", 0, "kick")
    composer.add_hit("Basic Rock", 8, "kick")

    # Snare on beats 2 and 4
    composer.add_hit("Basic Rock", 4, "snare")
    composer.add_hit("Basic Rock", 12, "snare")

    # Repeat pattern 4 times for a full section
    chart = ChartLoader.from_drum_pattern(
        pattern, title="Basic Rock Beat", difficulty=2
    )

    # Duplicate for 4 bars
    all_notes = list(chart.notes)
    bar_duration = 16 * (60.0 / 120 / 4)  # seconds per bar
    for repeat in range(1, 4):
        for note in chart.notes:
            from dorum_freak.game.note_chart import Note

            all_notes.append(
                Note(
                    time=note.time + bar_duration * repeat,
                    pad_name=note.pad_name,
                )
            )

    return NoteChart(
        title="Basic Rock Beat",
        artist="dorum-freak",
        bpm=120.0,
        notes=all_notes,
        difficulty=2,
    )


def create_simple_fill() -> NoteChart:
    """シンプルなフィルイン練習チャートを作成する.

    4小節のロックビート + 1小節のフィルイン

    Returns:
        フィルイン練習チャート
    """
    composer = DrumComposer()
    pattern = composer.create_pattern("Fill Practice", num_steps=16, bpm=100)

    # Basic beat (3 bars)
    for i in range(0, 16, 2):
        composer.add_hit("Fill Practice", i, "hihat_closed")
    composer.add_hit("Fill Practice", 0, "kick")
    composer.add_hit("Fill Practice", 8, "kick")
    composer.add_hit("Fill Practice", 4, "snare")
    composer.add_hit("Fill Practice", 12, "snare")

    chart = ChartLoader.from_drum_pattern(pattern, title="Fill Practice", difficulty=3)

    # Build 3 bars of basic beat
    all_notes = list(chart.notes)
    bar_duration = 16 * (60.0 / 100 / 4)

    for repeat in range(1, 3):
        for note in chart.notes:
            from dorum_freak.game.note_chart import Note

            all_notes.append(
                Note(
                    time=note.time + bar_duration * repeat,
                    pad_name=note.pad_name,
                )
            )

    # Fill bar (16th notes on toms descending)
    fill_start = bar_duration * 3
    step_duration = 60.0 / 100 / 4

    fill_pads = [
        "tom_high",
        "tom_high",
        "tom_mid",
        "tom_mid",
        "tom_low",
        "tom_low",
        "snare",
        "snare",
        "tom_high",
        "tom_mid",
        "tom_low",
        "snare",
        "kick",
        "kick",
        "crash",
        "crash",
    ]

    from dorum_freak.game.note_chart import Note

    for i, pad in enumerate(fill_pads):
        all_notes.append(Note(time=fill_start + i * step_duration, pad_name=pad))

    return NoteChart(
        title="Fill Practice",
        artist="dorum-freak",
        bpm=100.0,
        notes=all_notes,
        difficulty=3,
    )


def get_sample_charts() -> list[NoteChart]:
    """利用可能なサンプルチャートのリストを返す.

    Returns:
        サンプルチャートのリスト
    """
    return [
        create_basic_rock_beat(),
        create_simple_fill(),
    ]

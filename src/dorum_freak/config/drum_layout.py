"""ドラムセット配置設定モジュール."""

from dataclasses import dataclass, field


@dataclass
class DrumPad:
    """ドラムパッドの位置・属性を表すデータクラス."""

    name: str
    sound_name: str
    x: int
    y: int
    radius: int = 40
    color: tuple[int, int, int] = (0, 200, 100)


@dataclass
class DrumLayout:
    """ドラムセット全体の配置を表すデータクラス."""

    pads: list[DrumPad] = field(default_factory=list)

    @classmethod
    def default(cls) -> "DrumLayout":
        """デフォルトのドラムセット配置を返す.

        Returns:
            標準的なドラムセット配置
        """
        return cls(
            pads=[
                DrumPad(name="HiHat", sound_name="hihat_closed", x=150, y=300, radius=35, color=(200, 200, 0)),
                DrumPad(name="Snare", sound_name="snare", x=280, y=350, radius=45, color=(0, 150, 255)),
                DrumPad(name="Tom H", sound_name="tom_high", x=300, y=220, radius=35, color=(255, 100, 0)),
                DrumPad(name="Tom M", sound_name="tom_mid", x=400, y=230, radius=38, color=(255, 150, 0)),
                DrumPad(name="Tom L", sound_name="tom_low", x=480, y=320, radius=42, color=(255, 200, 0)),
                DrumPad(name="Crash", sound_name="crash", x=180, y=150, radius=45, color=(100, 255, 100)),
                DrumPad(name="Ride", sound_name="ride", x=520, y=180, radius=45, color=(100, 200, 255)),
                DrumPad(name="Kick", sound_name="kick", x=320, y=450, radius=50, color=(255, 50, 50)),
            ]
        )

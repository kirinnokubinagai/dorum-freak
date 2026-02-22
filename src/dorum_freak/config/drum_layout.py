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
    input_type: str = "hand"  # "hand" or "foot"

    def to_dict(self) -> dict:
        """JSON直列化可能な辞書を返す."""
        return {
            "name": self.name,
            "sound_name": self.sound_name,
            "x": self.x,
            "y": self.y,
            "radius": self.radius,
            "color": list(self.color),
            "input_type": self.input_type,
        }


@dataclass
class DrumLayout:
    """ドラムセット全体の配置を表すデータクラス."""

    pads: list[DrumPad] = field(default_factory=list)

    BASE_WIDTH = 640
    BASE_HEIGHT = 480

    @classmethod
    def default(cls) -> "DrumLayout":
        """デフォルトのドラムセット配置を返す.

        Returns:
            標準的なドラムセット配置
        """
        return cls(
            pads=[
                DrumPad(
                    name="HiHat",
                    sound_name="hihat_closed",
                    x=150,
                    y=300,
                    radius=35,
                    color=(200, 200, 0),
                ),
                DrumPad(
                    name="Snare",
                    sound_name="snare",
                    x=280,
                    y=350,
                    radius=45,
                    color=(0, 150, 255),
                ),
                DrumPad(
                    name="Tom H",
                    sound_name="tom_high",
                    x=300,
                    y=220,
                    radius=35,
                    color=(255, 100, 0),
                ),
                DrumPad(
                    name="Tom M",
                    sound_name="tom_mid",
                    x=400,
                    y=230,
                    radius=38,
                    color=(255, 150, 0),
                ),
                DrumPad(
                    name="Tom L",
                    sound_name="tom_low",
                    x=480,
                    y=320,
                    radius=42,
                    color=(255, 200, 0),
                ),
                DrumPad(
                    name="Crash",
                    sound_name="crash",
                    x=180,
                    y=150,
                    radius=45,
                    color=(100, 255, 100),
                ),
                DrumPad(
                    name="Ride",
                    sound_name="ride",
                    x=520,
                    y=180,
                    radius=45,
                    color=(100, 200, 255),
                ),
                DrumPad(
                    name="Kick",
                    sound_name="kick",
                    x=320,
                    y=450,
                    radius=50,
                    color=(255, 50, 50),
                    input_type="foot",
                ),
            ]
        )

    @classmethod
    def for_resolution(cls, width: int, height: int) -> "DrumLayout":
        """指定解像度にスケーリングされたデフォルト配置を返す.

        640x480を基準としてパッドの座標と半径をスケーリングする。
        縦横比が異なる場合は小さい方のスケール係数を半径に適用し、
        パッドが画面外にはみ出さないようにする。

        Args:
            width: 画面幅（ピクセル）
            height: 画面高さ（ピクセル）

        Returns:
            解像度に合わせてスケーリングされた配置
        """
        base = cls.default()
        scale_x = width / cls.BASE_WIDTH
        scale_y = height / cls.BASE_HEIGHT
        scale = min(scale_x, scale_y)

        scaled_pads = [
            DrumPad(
                name=pad.name,
                sound_name=pad.sound_name,
                x=int(pad.x * scale_x),
                y=int(pad.y * scale_y),
                radius=int(pad.radius * scale),
                color=pad.color,
                input_type=pad.input_type,
            )
            for pad in base.pads
        ]
        return cls(pads=scaled_pads)

    def update_pad_position(self, pad_name: str, x: int, y: int) -> bool:
        """パッドの位置を更新する.

        Args:
            pad_name: パッド名
            x: 新しいX座標
            y: 新しいY座標

        Returns:
            パッドが見つかり更新できた場合True
        """
        for pad in self.pads:
            if pad.name == pad_name:
                pad.x = x
                pad.y = y
                return True
        return False

    def to_dict(self) -> list[dict]:
        """全パッドのJSON直列化可能なリストを返す."""
        return [pad.to_dict() for pad in self.pads]

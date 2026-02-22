"""dorum-freak エントリーポイント."""

import argparse
import sys


def parse_args() -> argparse.Namespace:
    """コマンドライン引数を解析する.

    Returns:
        解析された引数
    """
    parser = argparse.ArgumentParser(description="dorum-freak: エアドラム リズムゲーム")
    parser.add_argument(
        "--camera",
        type=int,
        default=0,
        help="カメラデバイスID（デフォルト: 0）",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="YOLOモデルのパス（デフォルト: yolov8n-pose.pt）",
    )
    parser.add_argument(
        "--width",
        type=int,
        default=1280,
        help="ウィンドウ幅（デフォルト: 1280）",
    )
    parser.add_argument(
        "--height",
        type=int,
        default=720,
        help="ウィンドウ高さ（デフォルト: 720）",
    )
    parser.add_argument(
        "--mode",
        type=str,
        default="free",
        choices=["free", "rhythm"],
        help="起動時のゲームモード（デフォルト: free）",
    )
    parser.add_argument(
        "--server",
        action="store_true",
        help="WebSocketサーバーモードで起動（Electron連携用）",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8765,
        help="WebSocketポート番号（デフォルト: 8765）",
    )
    return parser.parse_args()


def main() -> None:
    """アプリケーションを起動する."""
    args = parse_args()

    if args.server:
        from dorum_freak.server import run_server

        run_server(
            camera_id=args.camera,
            model_path=args.model,
            width=args.width,
            height=args.height,
            port=args.port,
        )
    else:
        from PySide6.QtWidgets import QApplication

        from dorum_freak.gui.main_window import MainWindow

        app = QApplication(sys.argv)
        app.setApplicationName("dorum-freak")
        app.setOrganizationName("dorum-freak")

        window = MainWindow(
            camera_id=args.camera,
            model_path=args.model,
            width=args.width,
            height=args.height,
        )
        window.show()
        window.start()
        sys.exit(app.exec())


if __name__ == "__main__":
    main()

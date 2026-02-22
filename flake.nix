{
  description = "dorum-freak - Air drum desktop app";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixpkgs-unstable";
    flake-utils.url = "github:numtide/flake-utils";
  };

  outputs = { self, nixpkgs, flake-utils }:
    flake-utils.lib.eachDefaultSystem (system:
      let
        pkgs = import nixpkgs { inherit system; };
        python = pkgs.python311;

        nativeLibs = [
          pkgs.portaudio
          pkgs.libsndfile
        ];

        libPath = pkgs.lib.makeLibraryPath nativeLibs;

        # nix run . で起動するランナー
        # torch/ultralytics/PySide6 は nixpkgs にないため venv + pip で補完
        runApp = pkgs.writeShellScriptBin "dorum-freak" ''
          set -euo pipefail

          DATA_DIR="''${XDG_DATA_HOME:-$HOME/.local/share}/dorum-freak"
          VENV_DIR="$DATA_DIR/venv"

          if [ ! -f "$VENV_DIR/.installed" ]; then
            echo "dorum-freak: 初回セットアップ中..."
            mkdir -p "$DATA_DIR"
            ${python}/bin/python -m venv "$VENV_DIR"
            ${pkgs.uv}/bin/uv pip --python "$VENV_DIR/bin/python" install "${self}[gui]"
            touch "$VENV_DIR/.installed"
          fi

          export DYLD_LIBRARY_PATH="${libPath}''${DYLD_LIBRARY_PATH:+:$DYLD_LIBRARY_PATH}"
          exec "$VENV_DIR/bin/python" -m dorum_freak.main "$@"
        '';
      in
      {
        packages.default = pkgs.python311Packages.callPackage ./default.nix {
          inherit nativeLibs;
        };

        apps.default = {
          type = "app";
          program = "${runApp}/bin/dorum-freak";
        };

        devShells.default = pkgs.mkShell {
          packages = [
            python
            pkgs.uv
            pkgs.ruff
            pkgs.pkg-config
          ] ++ nativeLibs;

          env = {
            PYTHONDONTWRITEBYTECODE = "1";
          };

          shellHook = ''
            if [ ! -d .venv ]; then
              echo "Creating virtual environment..."
              ${python}/bin/python -m venv .venv
            fi
            source .venv/bin/activate

            if [ ! -f .venv/.installed ] || [ pyproject.toml -nt .venv/.installed ]; then
              echo "Installing dependencies with uv..."
              uv pip install -e ".[dev,gui]"
              touch .venv/.installed
            fi
          '';
        };
      }
    );
}

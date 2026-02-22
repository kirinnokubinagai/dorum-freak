{
  lib,
  buildPythonPackage,
  hatchling,
  nativeLibs,
  opencv4,
  numpy,
  sounddevice,
  soundfile,
  mido,
}:

buildPythonPackage {
  pname = "dorum-freak";
  version = "0.1.0";
  pyproject = true;

  src = lib.cleanSource ./.;

  build-system = [ hatchling ];

  dependencies = [
    opencv4
    numpy
    sounddevice
    soundfile
    mido
  ];

  buildInputs = nativeLibs;

  # torch, ultralytics, PySide6 are pip-only
  doCheck = false;

  meta = {
    description = "Air drum desktop app using camera and YOLO detection";
    license = lib.licenses.mit;
    platforms = lib.platforms.darwin ++ lib.platforms.linux;
  };
}

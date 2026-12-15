@echo off
setlocal
pushd "%~dp0" || exit /b 1
if not exist "Z_50_0260.bin" (
  echo Place your Nikon Z 50 C2.60 package Z_50_0260.bin next to this script.
  goto failed
)
if exist "out-YA" (
  echo Output folder out-YA already exists. Rename it before rebuilding.
  goto failed
)
py -3.12 -B "experiments\ya-isp\build_ya.py" --package "Z_50_0260.bin" -o "out-YA"
if errorlevel 1 goto failed
echo Ready: out-YA\YA-card.zip
echo Experimental. No files were written to your SD card.
popd
if /i not "%~1"=="--no-pause" pause
exit /b 0
:failed
echo YA build failed. Do not use incomplete output.
popd
if /i not "%~1"=="--no-pause" pause
exit /b 1

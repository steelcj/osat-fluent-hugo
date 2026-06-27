@echo off
rem hugo.cmd — wrapper rendered from the hugo-tool template by install-hugo.py.
rem The version below is substituted at install time. Do not edit the rendered
rem copy at %LOCALAPPDATA%\Programs\hugo.cmd by hand; rerun the installer instead.
if exist "%APPDATA%\hugo-tool\env.cmd" call "%APPDATA%\hugo-tool\env.cmd"
"%LOCALAPPDATA%\hugo-tool\__HUGO_VERSION__\hugo.exe" %*

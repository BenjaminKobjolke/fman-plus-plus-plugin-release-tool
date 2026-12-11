@echo off
uv run --directory "%~dp0." fman-plugin-release %*
exit /b %ERRORLEVEL%

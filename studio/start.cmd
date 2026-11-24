@echo off
rem Maizen Animation Studio: starts the server if port 4747 is silent, then opens the Edge app window.
rem Without a console window: start.vbs (the desktop shortcut uses it).
chcp 65001 >nul
cd /d "%~dp0"
node "%~dp0bin\open.mjs" %*

@echo off
title DocAI — Stop All Services
echo Stopping DocAI services...
taskkill /FI "WINDOWTITLE eq DocAI Backend*" /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq DocAI Frontend*" /F >nul 2>&1
echo Done.
pause

@echo off
start "LS Port API" cmd /k "%~dp0run-backend.cmd"
start "LS Port Web" cmd /k "%~dp0run-frontend.cmd"

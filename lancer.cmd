@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv-web\Scripts\python.exe" (
    python -m venv .venv-web || goto erreur
)
set "PY=.venv-web\Scripts\python.exe"
if not exist ".venv-web\web-ok" (
    "%PY%" -m pip install -r api\requirements.txt || goto erreur
    type nul > ".venv-web\web-ok"
)
if not exist frontend\dist\index.html (
    pushd frontend
    call npm ci || goto erreur
    call npm run build || goto erreur
    popd
)
"%PY%" -B -m unittest discover -s tests || goto erreur
"%PY%" -B demarrer.py
if errorlevel 1 goto erreur
exit /b 0
:erreur
echo Echec du lancement. Consultez WEB.md et les messages ci-dessus.
pause
exit /b 1

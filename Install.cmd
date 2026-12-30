@echo off
setlocal
echo Install DocPathCheck for your user using Python 3 and pip?
choice /C YN
if errorlevel 2 exit /b
pushd "%~dp0" || exit /b 1
py -3 -m pip install --user .
if errorlevel 1 goto failed
popd
echo Installed. From a repository, run py -3 -m docpathcheck .
pause
exit /b
:failed
popd
echo Check that Python 3.9 or newer and pip are installed.
pause
exit /b 1

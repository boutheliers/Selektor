@echo off
setlocal enabledelayedexpansion
chcp 65001 >nul

REM ============================================================
REM  Selektor - Limpieza del proyecto
REM  Generado el 2026-08-28
REM
REM  QUE HACE:
REM   1. Saca Selektor.exe y su musica de dist\ a una carpeta propia
REM   2. Borra dist\ y build\ (se regeneran con pyinstaller)
REM   3. Borra caches de Python (__pycache__, .pytest_cache)
REM   4. Aparta scripts muertos y carpetas de prueba en _papelera\
REM
REM  NADA SE BORRA SIN VUELTA ATRAS salvo las caches y dist/build,
REM  que son 100%% regenerables. Todo lo demas va a _papelera\ para
REM  que lo revises tu y la borres cuando compruebes que la app va.
REM ============================================================

cd /d "%~dp0"

if not exist "app.py" (
    echo [ERROR] No encuentro app.py. Este script debe estar en la raiz
    echo         del proyecto SelektorApp. Abortando sin tocar nada.
    pause
    exit /b 1
)

echo.
echo ==========================================
echo   LIMPIEZA DEL PROYECTO SELEKTOR
echo ==========================================
echo.
echo Carpeta: %CD%
echo.
echo Se va a:
echo   - Mover Selektor.exe + 46 mp3 a "%USERPROFILE%\Desktop\Selektor-app"
echo   - Borrar dist\ y build\
echo   - Borrar caches de Python
echo   - Apartar scripts muertos en _papelera\
echo.
set /p CONFIRMAR="Escribe SI para continuar: "
if /i not "%CONFIRMAR%"=="SI" (
    echo Cancelado. No se ha tocado nada.
    pause
    exit /b 0
)

set "DESTINO=%USERPROFILE%\Desktop\Selektor-app"

echo.
echo --- 1/4  Rescatando el .exe y su musica ---

if exist "dist\Selektor.exe" (
    if not exist "%DESTINO%" mkdir "%DESTINO%"
    if not exist "%DESTINO%\downloads" mkdir "%DESTINO%\downloads"

    move /y "dist\Selektor.exe" "%DESTINO%\" >nul
    echo   [OK] Selektor.exe -^> %DESTINO%

    if exist "dist\downloads" (
        move /y "dist\downloads\*.mp3" "%DESTINO%\downloads\" >nul 2>&1
        echo   [OK] mp3 de dist\downloads -^> %DESTINO%\downloads
    )
) else (
    echo   [--] No hay dist\Selektor.exe, salto este paso.
)

echo.
echo --- 2/4  Borrando carpetas de compilacion ---

if exist "dist" (
    rd /s /q "dist"
    echo   [OK] dist\ eliminada
)
if exist "build" (
    rd /s /q "build"
    echo   [OK] build\ eliminada
)

echo.
echo --- 3/4  Borrando caches de Python ---

for /d /r %%d in (__pycache__) do (
    if exist "%%d" rd /s /q "%%d"
)
echo   [OK] __pycache__ eliminadas

if exist ".pytest_cache" (
    rd /s /q ".pytest_cache"
    echo   [OK] .pytest_cache eliminada
)

echo.
echo --- 4/4  Apartando lo muerto en _papelera\ ---

if not exist "_papelera" mkdir "_papelera"
if not exist "_papelera\scripts" mkdir "_papelera\scripts"
if not exist "_papelera\carpetas" mkdir "_papelera\carpetas"

REM --- Carpetas ---
for %%c in (legacy imports downloads_test downloads_test2) do (
    if exist "%%c" (
        move /y "%%c" "_papelera\carpetas\" >nul 2>&1
        echo   [OK] %%c\ -^> _papelera\carpetas\
    )
)

REM --- Scripts de un solo uso: exploracion y depuracion ---
for %%f in (
    debug_mike_simonetti.py
    debug_shock_treatment.py
    debug_years.py
    inspect_db.py
    inspect_dirty_artists.py
    inspect_duplicates.py
    inspect_release_rows.py
    inspect_single_video.py
    inspect_singularity.py
    inspect_singularity_youtube.py
    inspect_youtube_metadata.py
    inspect_youtube_titles.py
    dry_run_discogs.py
    dry_run_musicbrainz.py
    cleanup_duplicates.py
    cleanup_release_rows.py
) do (
    if exist "%%f" move /y "%%f" "_papelera\scripts\" >nul 2>&1
)
echo   [OK] scripts debug/inspect/dry_run/cleanup -^> _papelera\scripts\

REM --- Pruebas manuales viejas de la raiz ---
REM  (la bateria real de tests vive en tests\ y NO se toca:
REM   pytest.ini fija testpaths=tests, asi que estos ni se ejecutan)
for %%f in (
    test_discogs_connection.py
    test_discogs_muestra.py
    test_discogs_muestra_v2.py
    test_discogs_muestra_v3.py
    test_discogs_search.py
    test_download_uno.py
    test_downloader_dos_tracks.py
    test_duplicate.py
    test_find_existing.py
    test_leer_playlist.py
    test_librosa.py
    test_librosa_real.py
    test_mis_playlists.py
    test_musicbrainz_connection.py
    test_musicbrainz_explorar.py
    test_musicbrainz_fix_sesion.py
    test_musicbrainz_session.py
    test_pyside.py
    test_repository.py
    test_spotify_connection.py
    test_tag_repository.py
    test_tags.py
    test_track_tags.py
    test_youtube_tracks.py
) do (
    if exist "%%f" move /y "%%f" "_papelera\scripts\" >nul 2>&1
)
echo   [OK] pruebas manuales viejas de la raiz -^> _papelera\scripts\

echo.
echo ==========================================
echo   LIMPIEZA TERMINADA
echo ==========================================
echo.
echo La app esta ahora en:  %DESTINO%
echo Lo apartado esta en:   %CD%\_papelera
echo.
echo SIGUIENTE PASO IMPORTANTE:
echo   1. Abre Selektor desde %DESTINO%\Selektor.exe y comprueba
echo      que todo funciona y que ves tu biblioteca.
echo   2. Ejecuta los tests:  pytest
echo   3. Si todo va bien, borra la carpeta _papelera a mano.
echo.
pause

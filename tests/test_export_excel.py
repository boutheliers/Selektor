import pandas as pd

from core.paths import get_output_dir
from export.excel import (
    _formatear_fecha,
    _construir_dataframe,
    save_playlist,
    save_library,
)


# --- _formatear_fecha -------------------------------------------------

def test_formatear_fecha_convierte_yyyymmdd():
    assert _formatear_fecha("20200615") == "2020-06-15"


def test_formatear_fecha_vacio_se_queda_vacio():
    assert _formatear_fecha("") == ""


def test_formatear_fecha_valor_corto_se_deja_tal_cual():
    assert _formatear_fecha("2020") == "2020"


def test_formatear_fecha_valor_no_numerico_se_deja_tal_cual():
    assert _formatear_fecha("abcd1234") == "abcd1234"


def test_formatear_fecha_none_se_deja_tal_cual():
    assert _formatear_fecha(None) is None


# --- save_library -------------------------------------------------------

def test_save_library_crea_archivo_xlsx(tmp_data_dir, make_track):
    tracks = [
        make_track(label="Sello A", tags=["techno", "dark"], rating=5, favorite=True),
        make_track(label="Sello B", tags=["house"], rating=3, favorite=False),
    ]

    ruta = save_library(tracks)

    esperado = get_output_dir() / "biblioteca.xlsx"
    assert str(esperado) == ruta
    assert esperado.exists()

    df = pd.read_excel(esperado)
    assert len(df) == 2
    assert list(df["Artista"]) == [tracks[0].artist, tracks[1].artist]
    assert list(df["Tema"]) == [tracks[0].title, tracks[1].title]
    assert list(df["Tags"]) == ["techno, dark", "house"]
    assert list(df["Favorito"]) == [True, False]


def test_save_library_con_tres_tracks(tmp_data_dir, make_track):
    tracks = [make_track() for _ in range(3)]

    save_library(tracks)

    df = pd.read_excel(get_output_dir() / "biblioteca.xlsx")
    assert len(df) == 3


# --- save_playlist --------------------------------------------------------

def test_save_playlist_crea_archivo_playlist_xlsx(tmp_data_dir, make_track):
    tracks = [
        make_track(label="Sello X", tags=["ambient"], rating=4),
    ]

    ruta = save_playlist(tracks)

    esperado = get_output_dir() / "playlist.xlsx"
    assert str(esperado) == ruta
    assert esperado.exists()
    # save_playlist no debe crear biblioteca.xlsx
    assert not (get_output_dir() / "biblioteca.xlsx").exists()

    df = pd.read_excel(esperado)
    assert len(df) == 1
    assert df.iloc[0]["Artista"] == tracks[0].artist
    assert df.iloc[0]["Tags"] == "ambient"

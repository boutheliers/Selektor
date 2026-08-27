from services.parser import parse_title


def test_separa_artista_y_tema():
    resultado = parse_title("Artista - Tema")
    assert resultado == {"artist": "Artista", "track": "Tema", "version": ""}


def test_separa_version_entre_parentesis_y_la_quita_del_titulo():
    resultado = parse_title("Artista - Tema (Radio Edit)")
    assert resultado["artist"] == "Artista"
    assert resultado["track"] == "Tema"
    assert resultado["version"] == "Radio Edit"


def test_sin_guion_todo_va_a_track_y_artist_queda_vacio():
    resultado = parse_title("Un Titulo Cualquiera")
    assert resultado["artist"] == ""
    assert resultado["track"] == "Un Titulo Cualquiera"
    assert resultado["version"] == ""


def test_guiones_unicode_se_normalizan_igual_que_guion_normal():
    esperado = {"artist": "Artista", "track": "Tema", "version": ""}
    assert parse_title("Artista – Tema") == esperado
    assert parse_title("Artista — Tema") == esperado
    assert parse_title("Artista − Tema") == esperado


def test_espacios_sobrantes_se_recortan_en_los_tres_campos():
    resultado = parse_title("  Artista   -   Tema  ( Radio Edit )  ")
    assert resultado["artist"] == "Artista"
    assert resultado["track"] == "Tema"
    assert resultado["version"] == "Radio Edit"


def test_parentesis_sin_guion_solo_version_sin_artista():
    resultado = parse_title("Tema Suelto (Extended Mix)")
    assert resultado["artist"] == ""
    assert resultado["track"] == "Tema Suelto"
    assert resultado["version"] == "Extended Mix"

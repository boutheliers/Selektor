from unittest.mock import MagicMock

from core.paths import get_config_path
from core.user_config import (
    load_user_config,
    save_user_config,
    get_discogs_token,
)


def test_load_user_config_devuelve_vacio_si_no_existe(tmp_data_dir):
    assert load_user_config() == {}


def test_save_y_load_user_config_roundtrip(tmp_data_dir):
    save_user_config({"a": 1})

    assert load_user_config() == {"a": 1}


def test_load_user_config_json_corrupto_devuelve_vacio(tmp_data_dir):
    config_path = get_config_path()
    config_path.write_text("esto no es json valido {{{", encoding="utf-8")

    assert load_user_config() == {}


def test_get_discogs_token_devuelve_token_ya_guardado_sin_llamar_asker(tmp_data_dir):
    save_user_config({"discogs_token": "token-existente"})
    asker = MagicMock()

    token = get_discogs_token(asker=asker)

    assert token == "token-existente"
    asker.assert_not_called()


def test_get_discogs_token_llama_asker_una_vez_si_no_hay_token(tmp_data_dir):
    asker = MagicMock(return_value="token-nuevo")

    token = get_discogs_token(asker=asker)

    assert token == "token-nuevo"
    asker.assert_called_once()


def test_get_discogs_token_guarda_token_devuelto_por_asker(tmp_data_dir):
    asker_inicial = MagicMock(return_value="token-guardado")
    get_discogs_token(asker=asker_inicial)

    asker_segundo = MagicMock()
    token = get_discogs_token(asker=asker_segundo)

    assert token == "token-guardado"
    asker_segundo.assert_not_called()


def test_get_discogs_token_no_guarda_si_asker_devuelve_vacio(tmp_data_dir):
    asker = MagicMock(return_value="")

    token = get_discogs_token(asker=asker)

    assert token == ""
    config = load_user_config()
    assert config.get("discogs_token", "") == ""


def test_get_discogs_token_no_guarda_si_asker_devuelve_solo_espacios(tmp_data_dir):
    asker = MagicMock(return_value="   ")

    token = get_discogs_token(asker=asker)

    assert token == ""
    config = load_user_config()
    assert config.get("discogs_token", "") == ""

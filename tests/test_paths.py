import sys
from pathlib import Path

import core.paths as paths_module


def test_is_frozen_false_en_entorno_de_test():
    assert paths_module.is_frozen() is False


def test_get_data_dir_no_frozen_devuelve_raiz_del_proyecto():
    # Sin mockear nada: es justo el escenario que se comprueba aquí
    # (is_frozen() == False -> carpeta del propio proyecto).
    data_dir = paths_module.get_data_dir()

    assert data_dir.exists()
    assert data_dir == Path(__file__).resolve().parent.parent


def test_get_database_path_crea_carpeta_database(tmp_data_dir):
    db_path = paths_module.get_database_path()

    assert db_path == tmp_data_dir / "database" / "tracks.db"
    assert db_path.parent.exists()


def test_get_output_dir_crea_carpeta_output(tmp_data_dir):
    output_dir = paths_module.get_output_dir()

    assert output_dir == tmp_data_dir / "output"
    assert output_dir.exists()


def test_get_downloads_dir_crea_carpeta_downloads(tmp_data_dir):
    downloads_dir = paths_module.get_downloads_dir()

    assert downloads_dir == tmp_data_dir / "downloads"
    assert downloads_dir.exists()


def test_get_config_path_no_crea_el_archivo(tmp_data_dir):
    config_path = paths_module.get_config_path()

    assert config_path == tmp_data_dir / "user_config.json"
    assert not config_path.exists()


def test_get_icon_path_no_frozen():
    icon_path = paths_module.get_icon_path()

    assert icon_path.name == "icono.ico"
    assert icon_path.parent.name == "assets"
    assert icon_path.parent.parent == Path(__file__).resolve().parent.parent


def test_get_icon_path_frozen(monkeypatch):
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "_MEIPASS", "/una/ruta/falsa", raising=False)

    icon_path = paths_module.get_icon_path()

    assert icon_path == Path("/una/ruta/falsa/assets/icono.ico")

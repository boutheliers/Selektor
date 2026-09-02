"""
Tests de la persistencia de la V3: lugares, sets y tracklists.

Usan los fixtures compartidos `repo` y `make_track` de conftest.py,
que trabajan sobre una base de datos temporal nueva por test.
"""

import pytest

from models.venue import Venue
from models.set import Set, ESTADO_EN_CURSO, ESTADO_TOCADO


@pytest.fixture
def track_ids(repo, make_track):
    """Cinco tracks guardados; devuelve sus ids en orden."""
    ids = []
    for _ in range(5):
        t = make_track()
        repo.save(t)
        ids.append(repo.find_existing(t.artist, t.title, t.version).id)
    return ids


# ---------------------------------------------------------------------
# Lugares
# ---------------------------------------------------------------------

def test_guardar_un_lugar_y_recuperarlo(repo):
    venue_id = repo.save_venue(Venue(name="Sala Apolo", city="Barcelona", capacity=800))

    guardado = repo.get_venue(venue_id)

    assert guardado.name == "Sala Apolo"
    assert guardado.city == "Barcelona"
    assert guardado.capacity == 800
    assert guardado.created_at != ""


def test_guardar_el_mismo_lugar_escrito_distinto_no_crea_duplicado(repo):
    """
    Es la razon de ser de la normalizacion: sin esto, cada errata al
    escribir partiria el historico de la sala en varios lugares.
    """
    primero = repo.save_venue(Venue(name="Razzmatazz"))
    segundo = repo.save_venue(Venue(name="  RAZZMATAZZ  "))

    assert primero == segundo
    assert len(repo.get_all_venues()) == 1


def test_actualizar_un_lugar_no_borra_lo_que_ya_sabias_de_el(repo):
    """
    Escribir el nombre a la carrera al crear un set no puede vaciar la
    ciudad ni las notas que tenias de esa cabina.
    """
    venue_id = repo.save_venue(Venue(
        name="Apolo", city="Barcelona",
        notes="La cabina no tiene monitores decentes",
    ))

    repo.save_venue(Venue(name="Apolo"))

    guardado = repo.get_venue(venue_id)
    assert guardado.city == "Barcelona"
    assert "monitores" in guardado.notes


def test_actualizar_un_lugar_si_cambia_lo_que_le_pasas(repo):
    venue_id = repo.save_venue(Venue(name="Apolo", city="Barcelona"))

    repo.save_venue(Venue(id=venue_id, name="Apolo", city="Madrid", capacity=500))

    guardado = repo.get_venue(venue_id)
    assert guardado.city == "Madrid"
    assert guardado.capacity == 500


def test_un_lugar_sin_nombre_es_un_error(repo):
    with pytest.raises(ValueError):
        repo.save_venue(Venue(name="   "))


def test_find_venue_by_name_ignora_mayusculas_y_acentos(repo):
    repo.save_venue(Venue(name="El Sótano"))

    assert repo.find_venue_by_name("el sotano") is not None
    assert repo.find_venue_by_name("EL SÓTANO") is not None
    assert repo.find_venue_by_name("otra sala") is None


def test_get_or_create_venue_reutiliza_el_existente(repo):
    primero = repo.get_or_create_venue("Moog", city="Barcelona")
    segundo = repo.get_or_create_venue("moog")

    assert primero == segundo


# ---------------------------------------------------------------------
# Sets
# ---------------------------------------------------------------------

def test_guardar_un_set_completo_y_recuperarlo(repo):
    venue_id = repo.get_or_create_venue("Apolo")

    set_id = repo.save_set(Set(
        venue_id=venue_id, name="Nitsa", date="2026-09-12",
        start_time="02:00", end_time="06:00",
        party_type="semanal", promoter="Nitsa Club",
        audience="Habitual del club, mucha gente joven",
        previous_dj="Un b2b de house",
        expectations="Que suba desde donde lo dejen",
        expected_attendance=600,
    ))

    guardado = repo.get_set(set_id)

    assert guardado.name == "Nitsa"
    assert guardado.venue_id == venue_id
    assert guardado.expected_attendance == 600
    assert guardado.previous_dj == "Un b2b de house"
    assert guardado.duracion_horas() == 4.0
    assert guardado.esta_planificado() is True


def test_editar_un_set_sobreescribe_de_verdad(repo):
    """
    Al contrario que los tracks (donde el enriquecimiento solo rellena
    huecos), un set lo escribe el usuario a mano: si borra el aforo
    esperado es porque quiere borrarlo.
    """
    set_id = repo.save_set(Set(name="Bolo", expected_attendance=600))

    guardado = repo.get_set(set_id)
    guardado.expected_attendance = None
    guardado.name = "Bolo (cambiado)"
    repo.save_set(guardado)

    releido = repo.get_set(set_id)
    assert releido.expected_attendance is None
    assert releido.name == "Bolo (cambiado)"


def test_un_estado_invalido_es_un_error(repo):
    with pytest.raises(ValueError):
        repo.save_set(Set(name="Bolo", status="inventado"))

    set_id = repo.save_set(Set(name="Bolo"))
    with pytest.raises(ValueError):
        repo.cambiar_estado_set(set_id, "inventado")


def test_el_set_recorre_su_ciclo_de_vida(repo):
    """
    El "antes y durante": el mismo registro cambia de estado en vez de
    cerrarse al guardar.
    """
    set_id = repo.save_set(Set(name="Bolo"))

    assert repo.cambiar_estado_set(set_id, ESTADO_EN_CURSO) is True
    assert repo.get_set(set_id).esta_en_curso() is True

    repo.cambiar_estado_set(set_id, ESTADO_TOCADO)
    assert repo.get_set(set_id).esta_tocado() is True


def test_editar_en_directo_el_aforo_real(repo):
    set_id = repo.save_set(Set(name="Bolo", expected_attendance=600))

    en_curso = repo.get_set(set_id)
    en_curso.real_attendance = 380
    en_curso.status = ESTADO_EN_CURSO
    repo.save_set(en_curso)

    guardado = repo.get_set(set_id)
    assert guardado.expected_attendance == 600
    assert guardado.real_attendance == 380


def test_historico_por_lugar_ordenado_del_mas_reciente_al_mas_antiguo(repo):
    apolo = repo.get_or_create_venue("Apolo")
    razz = repo.get_or_create_venue("Razzmatazz")

    repo.save_set(Set(venue_id=apolo, name="Viejo", date="2025-01-10"))
    repo.save_set(Set(venue_id=apolo, name="Reciente", date="2026-06-20"))
    repo.save_set(Set(venue_id=razz, name="Otra sala", date="2026-07-01"))

    historico = repo.get_sets_by_venue(apolo)

    assert [s.name for s in historico] == ["Reciente", "Viejo"]


def test_eliminar_un_set_borra_su_tracklist_pero_no_los_tracks(repo, track_ids):
    set_id = repo.save_set(Set(name="Bolo"))
    repo.set_tracklist(set_id, track_ids[:3])

    assert repo.eliminar_set(set_id) is True

    assert repo.get_set(set_id) is None
    assert repo.get_tracklist(set_id) == []
    # La biblioteca sigue intacta.
    assert len(repo.get_all()) == 5


# ---------------------------------------------------------------------
# Tracklist
# ---------------------------------------------------------------------

def test_guardar_una_tracklist_conserva_el_orden(repo, track_ids):
    set_id = repo.save_set(Set(name="Bolo"))

    esperado = [track_ids[3], track_ids[0], track_ids[4]]
    repo.set_tracklist(set_id, esperado)

    assert [st.track_id for st in repo.get_tracklist(set_id)] == esperado
    assert [st.position for st in repo.get_tracklist(set_id)] == [0, 1, 2]


def test_reordenar_la_tracklist_no_borra_lo_ya_pinchado(repo, track_ids):
    """
    Reordenar a mitad de sesion no puede perder el registro de lo que
    ya sono: eso son hechos, y perderlos vacia de sentido el historico.
    """
    set_id = repo.save_set(Set(name="Bolo"))
    repo.set_tracklist(set_id, track_ids[:3])

    repo.marcar_track_pinchado(set_id, track_ids[0])

    # Le damos la vuelta a la lista.
    repo.set_tracklist(set_id, list(reversed(track_ids[:3])))

    lista = {st.track_id: st for st in repo.get_tracklist(set_id)}
    assert lista[track_ids[0]].played is True
    assert lista[track_ids[0]].played_at != ""
    assert lista[track_ids[1]].played is False


def test_quitar_de_la_lista_un_track_ya_pinchado_lo_conserva_al_final(repo, track_ids):
    """
    Pincharlo ya ocurrio: sacarlo del plan no lo puede des-pinchar.
    """
    set_id = repo.save_set(Set(name="Bolo"))
    repo.set_tracklist(set_id, track_ids[:3])
    repo.marcar_track_pinchado(set_id, track_ids[0])

    repo.set_tracklist(set_id, track_ids[1:3])

    lista = repo.get_tracklist(set_id)
    assert [st.track_id for st in lista] == [track_ids[1], track_ids[2], track_ids[0]]
    assert lista[-1].played is True


def test_una_tracklist_no_admite_duplicados(repo, track_ids):
    set_id = repo.save_set(Set(name="Bolo"))

    repo.set_tracklist(set_id, [track_ids[0], track_ids[1], track_ids[0]])

    assert [st.track_id for st in repo.get_tracklist(set_id)] == [track_ids[0], track_ids[1]]


def test_marcar_y_desmarcar_pinchado(repo, track_ids):
    set_id = repo.save_set(Set(name="Bolo"))
    repo.set_tracklist(set_id, track_ids[:2])

    assert repo.marcar_track_pinchado(set_id, track_ids[0]) is True
    assert repo.get_tracklist(set_id)[0].played is True

    repo.marcar_track_pinchado(set_id, track_ids[0], pinchado=False)
    primero = repo.get_tracklist(set_id)[0]
    assert primero.played is False
    assert primero.played_at == ""


def test_anadir_un_track_improvisado_va_al_final_y_queda_marcado(repo, track_ids):
    """
    El caso de cabina: algo que no estaba en el plan y decides pinchar
    sobre la marcha.
    """
    set_id = repo.save_set(Set(name="Bolo"))
    repo.set_tracklist(set_id, track_ids[:2])

    repo.anadir_track_a_set(set_id, track_ids[4], improvised=True, played=True)

    lista = repo.get_tracklist(set_id)
    assert lista[-1].track_id == track_ids[4]
    assert lista[-1].improvised is True
    assert lista[-1].played is True
    assert lista[-1].played_at != ""


def test_anadir_un_track_que_ya_esta_no_lo_duplica(repo, track_ids):
    set_id = repo.save_set(Set(name="Bolo"))
    repo.set_tracklist(set_id, track_ids[:2])

    repo.anadir_track_a_set(set_id, track_ids[0])

    assert len(repo.get_tracklist(set_id)) == 2


def test_quitar_un_track_de_la_lista(repo, track_ids):
    set_id = repo.save_set(Set(name="Bolo"))
    repo.set_tracklist(set_id, track_ids[:3])

    assert repo.quitar_track_de_set(set_id, track_ids[1]) is True

    assert [st.track_id for st in repo.get_tracklist(set_id)] == [track_ids[0], track_ids[2]]


# ---------------------------------------------------------------------
# Materia prima del motor de sugerencia (Sprint 4)
# ---------------------------------------------------------------------

def test_lo_pinchado_en_un_lugar_solo_cuenta_lo_que_sono_de_verdad(repo, track_ids):
    """
    Planificar un track no es haberlo pinchado. El motor del Sprint 4
    penaliza repetir en una sala, y para eso necesita hechos, no
    listas que quiza nunca se tocaron.
    """
    apolo = repo.get_or_create_venue("Apolo")
    set_id = repo.save_set(Set(venue_id=apolo, name="Bolo", date="2026-05-01"))

    repo.set_tracklist(set_id, track_ids[:3])
    repo.marcar_track_pinchado(set_id, track_ids[0])

    pinchados = repo.get_tracks_pinchados_en_lugar(apolo)

    assert track_ids[0] in pinchados
    assert track_ids[1] not in pinchados
    assert pinchados[track_ids[0]] == "2026-05-01"


def test_lo_pinchado_en_un_lugar_se_queda_con_la_fecha_mas_reciente(repo, track_ids):
    apolo = repo.get_or_create_venue("Apolo")

    viejo = repo.save_set(Set(venue_id=apolo, name="Viejo", date="2025-02-01"))
    reciente = repo.save_set(Set(venue_id=apolo, name="Reciente", date="2026-04-01"))

    for set_id in (viejo, reciente):
        repo.set_tracklist(set_id, [track_ids[0]])
        repo.marcar_track_pinchado(set_id, track_ids[0])

    pinchados = repo.get_tracks_pinchados_en_lugar(apolo)

    assert pinchados[track_ids[0]] == "2026-04-01"


def test_lo_pinchado_en_una_sala_no_se_cuenta_en_otra(repo, track_ids):
    apolo = repo.get_or_create_venue("Apolo")
    razz = repo.get_or_create_venue("Razzmatazz")

    set_apolo = repo.save_set(Set(venue_id=apolo, name="En Apolo", date="2026-05-01"))
    repo.set_tracklist(set_apolo, [track_ids[0]])
    repo.marcar_track_pinchado(set_apolo, track_ids[0])

    assert repo.get_tracks_pinchados_en_lugar(razz) == {}


# ---------------------------------------------------------------------
# La migracion no toca lo que ya habia
# ---------------------------------------------------------------------

def test_initialize_es_idempotente_y_respeta_los_datos_existentes(repo, make_track):
    """
    initialize() se ejecuta en cada arranque de la app. Volver a
    llamarlo con la biblioteca llena no puede perder nada.
    """
    t = make_track()
    repo.save(t)
    venue_id = repo.save_venue(Venue(name="Apolo"))
    set_id = repo.save_set(Set(venue_id=venue_id, name="Bolo"))

    repo.initialize()

    assert len(repo.get_all()) == 1
    assert repo.get_venue(venue_id) is not None
    assert repo.get_set(set_id) is not None

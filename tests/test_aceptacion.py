from contextlib import closing
from pathlib import Path
from decimal import Decimal
from unittest.mock import patch
import sqlite3
import json
import pytest

import main
from src.aplicacion import ServicioEmpleados
from src.repositorio import RepositorioSQLite
from src.modelos import CatalogoModalidades, Alcance
from src.dialogos import DialogoAumento, DialogoPlanilla, DialogoEmpleado
from tests.test_revision import servicio, ventana


@pytest.mark.parametrize("demo,personal", [(True, True), (False, False), (True, False), (False, True)])
def test_inicio(tmp_path, demo, personal):
    archivo = tmp_path / "otra" / "ficha.db"
    args = (["--demo"] if demo else []) + (["--datos", str(archivo)] if personal else [])
    with patch("main.AplicacionEscritorio") as ui:
        main.Arranque().ejecutar(args, tmp_path)
        s, ruta, modo = ui.call_args.args
        assert modo == demo and len(s.empresa.todos()) == (4 if demo else 0)
        assert ruta == (archivo if personal else tmp_path / "datos" / ("demostracion.sqlite3" if demo else "huamanga.sqlite3"))
        s.configurar("Persistente")
        revision = s.empresa.revision
        main.Arranque().ejecutar(args, tmp_path)
        recarga = ui.call_args.args[0].empresa
        assert recarga.razon_social == "Persistente" and recarga.revision == revision
        assert ui.return_value.mainloop.call_count == 2


def test_inicio_fallido(tmp_path):
    ruta = tmp_path / "invalida.db"
    ruta.write_bytes(b"no es sqlite" * 100)
    with patch("main.tk.Tk") as tk, patch("main.messagebox.showerror") as msg, pytest.raises(sqlite3.Error):
        main.Arranque().ejecutar(["--datos", str(ruta)], tmp_path)
    tk.return_value.destroy.assert_called_once()
    msg.assert_called_once()


def test_migracion_v1(tmp_path):
    ruta = tmp_path / "anterior.db"
    viejo = dict(empresa="Prueba", periodo="2026-11", alcance="Toda la empresa", revision=3,
                 fecha="2026-11-30", filas=[dict(dni="00000001", nombre="Ana", area="A",
                 modalidad="En planilla", bruto=1000.5, descuento=130.07, neto=870.43)])
    with closing(sqlite3.connect(ruta)) as db, db:
        db.executescript(Path(__file__).with_name("v1.sql").read_text() + """
        PRAGMA user_version=1;
        INSERT INTO configuracion VALUES (1,'Prueba',3);
        INSERT INTO departamentos VALUES ('A');
        INSERT INTO empleados VALUES ('00000001','Ana','planilla','A','{"sueldo_base":1000.50}');
        INSERT INTO actividad VALUES (1,'2026-11-30','Alta','Prueba');
        """)
        db.execute("INSERT INTO planillas VALUES (1,?,?,?,?,?,?)",
                   ("2026-11","Toda la empresa","2026-11-30",1,870.43,json.dumps(viejo)))
    c = CatalogoModalidades()
    repo = RepositorioSQLite(ruta, c)
    assert repo.cargar().todos()[0].calcular_salario() == Decimal("870.44")
    assert repo.obtener_planilla(1).total == Decimal("870.43")
    assert repo.historial()[0]["accion"] == "Alta"
    assert repo.planillas()[0]["clase"] == "legado"
    with closing(sqlite3.connect(next(tmp_path.glob("*.bak")))) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 1
    RepositorioSQLite(ruta, c)
    assert len(list(tmp_path.glob("*.bak"))) == 1


def test_abortar_migracion(tmp_path):
    ruta = tmp_path / "incompleta.sqlite"
    with closing(sqlite3.connect(ruta)) as db:
        db.executescript("PRAGMA user_version=1; CREATE TABLE planillas(id INTEGER);")
    with pytest.raises(sqlite3.Error):
        RepositorioSQLite(ruta, CatalogoModalidades())
    with closing(sqlite3.connect(ruta)) as db:
        assert db.execute("PRAGMA user_version").fetchone()[0] == 1
        assert len(db.execute("PRAGMA table_info(planillas)").fetchall()) == 1
        db.execute("PRAGMA user_version=3")
    with pytest.raises(ValueError):
        RepositorioSQLite(ruta, CatalogoModalidades())


def test_concurrencia(servicio):
    servicio.cargar_demostracion()
    otra = ServicioEmpleados(servicio.repositorio, servicio.catalogo)
    v = servicio.simular(10)
    otra.configurar("Cambio")
    for _ in range(2):
        with pytest.raises(ValueError, match="cambiaron"):
            servicio.confirmar(v)
    assert servicio.planilla("2026-12").total == Decimal("12193.62")


def test_interrupcion_guardado(servicio):
    servicio.cargar_demostracion()
    antes = servicio.planilla("2026-12")
    with closing(sqlite3.connect(servicio.repositorio.ruta)) as db:
        db.execute("CREATE TRIGGER fallo BEFORE INSERT ON actividad BEGIN SELECT RAISE(ABORT,'fallo'); END;")
    with pytest.raises(sqlite3.Error):
        servicio.aumentar(10)
    servicio.actualizar()
    assert servicio.planilla("2026-12").filas == antes.filas
    assert len(servicio.repositorio.historial()) == 1


def test_homonimos_mismas_filas(servicio):
    area, datos = servicio.datos_demostracion()[0]
    servicio.registrar("Toda la empresa", datos)
    for destino in (Alcance.GLOBAL, "Toda la empresa"):
        servicio.repositorio.guardar_planilla(servicio.planilla("2026-12", destino))
    assert [servicio.repositorio.obtener_planilla(i).clase for i in (1, 2)] == ["global", "area"]


class TestAceptacion:
    def test_ambiguedad(self, ventana):
        s = ventana.servicio
        s.renombrar_departamento("Ventas", "Toda la empresa")
        s.renombrar_departamento("Soporte", "Todos los departamentos")
        ventana.navegar("empleados")
        v = ventana.vista
        v.selector.current(v.selector.destinos.index("Todos los departamentos"))
        ventana.update()
        assert len(v.tabla.arbol.get_children()) == 2
        ventana.navegar("planillas")
        v = ventana.vista
        v.selector.current(v.selector.destinos.index("Toda la empresa"))
        with pytest.raises(ValueError):
            v.comprobar()
        v.preparar()
        assert len(v.planilla.filas) == 2
        sugerida = DialogoAumento(ventana, destino=v.selector.destino())
        assert len(sugerida.vista.filas) == 2
        sugerida.destroy()
        dlg = DialogoAumento(ventana)
        dlg.selector.current(dlg.selector.destinos.index("Toda la empresa"))
        ventana.update()
        assert len(dlg.vista.filas) == 2
        antes = {e.dni: e.calcular_salario() for e in s.empresa.todos()}
        historial = s.repositorio.historial()
        with patch("src.dialogos.messagebox.askyesno", return_value=False):
            dlg.aplicar()
        assert s.repositorio.historial() == historial
        assert antes == {e.dni: e.calcular_salario() for e in s.repositorio.cargar().todos()}
        with patch("src.dialogos.messagebox.askyesno", return_value=True):
            dlg.aplicar()
        s.actualizar()
        cambiados = {e.dni for e in s.empresa.todos() if antes[e.dni] != e.calcular_salario()}
        assert cambiados == {"70123456", "72345678"}

    def test_archivo(self, ventana, tmp_path):
        ventana.navegar("planillas")
        v = ventana.vista
        with patch("src.interfaz.messagebox.showinfo"):
            v.archivar()
        for tipo in ("csv", "html"):
            ruta = tmp_path / ("salida." + tipo)
            with patch("src.interfaz.filedialog.asksaveasfilename", return_value=str(ruta)), patch("webbrowser.open"):
                v.exportar(tipo)
            assert ruta.stat().st_size > 100
        ventana.navegar("historial")
        v = ventana.vista
        v.consulta.set("inexistente")
        assert not v.planillas.arbol.get_children()
        v.consulta.set("")
        v.planillas.arbol.selection_set("1")
        v.abrir()
        assert isinstance(ventana.grab_current(), DialogoPlanilla)
        ventana.grab_current().destroy()
        ventana.navegar("configuracion")
        with patch("src.interfaz.filedialog.asksaveasfilename", return_value=str(tmp_path / "copia.db")):
            ventana.vista.respaldo()
        assert (tmp_path / "copia.db").exists()

    def test_areas(self, ventana):
        ventana.navegar("departamentos")
        with patch("src.interfaz.simpledialog.askstring", side_effect=["Uno", "Dos"]):
            ventana.vista.crear()
            ventana.vista.tabla.arbol.selection_set("Uno")
            ventana.vista.renombrar()
        ventana.vista.tabla.arbol.selection_set("Ventas")
        with pytest.raises(ValueError):
            ventana.vista.eliminar()
        ventana.vista.tabla.arbol.selection_set("Dos")
        with patch("src.interfaz.messagebox.askyesno", return_value=True):
            ventana.vista.eliminar()
            ventana.navegar("empleados")
            ventana.vista.tabla.arbol.selection_set("70123456")
            ventana.vista.editar()
            ventana.grab_current().destroy()
            ventana.vista.aumento()
            dlg = ventana.grab_current()
            dlg.porcentaje.set("0")
            with pytest.raises(ValueError):
                dlg.aplicar()
            dlg.destroy()
            ventana.vista.eliminar()
            assert len(ventana.servicio.empresa.todos()) == 3

    @pytest.mark.parametrize("tamano", ["1100x760", "1366x768", "1920x1080"])
    def test_resolucion(self, ventana, tamano):
        ventana.maxsize(2400, 1400)
        ventana.geometry(tamano)
        for seccion in ventana.VISTAS:
            ventana.navegar(seccion)
            ventana.update()
            assert ventana.seccion == seccion
            assert (ventana.winfo_width(), ventana.winfo_height()) == tuple(map(int, tamano.split("x")))
            pendientes = [ventana.vista]
            while pendientes:
                w = pendientes.pop()
                pendientes.extend(w.winfo_children())
                if w.winfo_class() == "Button":
                    assert w.winfo_ismapped() and w.winfo_width() >= w.winfo_reqwidth(), w.cget("text")
            if seccion == "empleados":
                ventana.vista.tabla.ordenar("nombre")
                assert ventana.vista.tabla.arbol.get_children()[0] == "70123456"
                ventana.focus_force()
                ventana.event_generate("<Control-n>")
                ventana.update()
                dlg = ventana.grab_current()
                assert isinstance(dlg, DialogoEmpleado)
                dlg.destroy()

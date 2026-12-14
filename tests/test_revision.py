"""Experimentos aislados y pruebas gráficas sobre una base efímera."""
from copy import deepcopy
from decimal import Decimal
from unittest.mock import patch
import pytest

from src.aplicacion import ServicioEmpleados
from src.modelos import CatalogoModalidades, Empleado, EmpleadoPlanilla, Empresa, Gerente, Practicante
from src.repositorio import RepositorioEmpresa, RepositorioSQLite
from src.interfaz import AplicacionEscritorio, DialogoEmpleado
from src.componentes import Tabla, Componentes


class Memoria(RepositorioEmpresa):
    """Doble de prueba limitado a la carga y al guardado del agregado."""
    def __init__(self):
        self.estado = Empresa()

    def cargar(self):
        return deepcopy(self.estado)

    def guardar(self, empresa, accion, detalle):
        empresa.revision += 1
        self.estado = deepcopy(empresa)

    def _fuera_del_ensayo(self, *args):
        raise NotImplementedError

    guardar_planilla = planillas = obtener_planilla = historial = respaldo = _fuera_del_ensayo


@pytest.fixture
def servicio(tmp_path):
    catalogo = CatalogoModalidades()
    return ServicioEmpleados(RepositorioSQLite(tmp_path / "personal.db", catalogo), catalogo)


class TestExperimentos:
    @pytest.mark.parametrize("campo,valor", [
        ("sueldo_base", -1), ("dni", "70123456"), ("dni", "1234567"),
        ("nombre", " "), ("horas", -1), ("bono", -1)
    ])
    def test_integridad(self, servicio, campo, valor):
        servicio.cargar_demostracion()
        registros = servicio.datos_demostracion()
        area, datos = registros[{"horas": 1, "bono": 2}.get(campo, 0)]
        datos["dni"] = "87654321"
        destino = datos if campo in ("dni", "nombre") else datos["parametros"]
        destino[campo] = valor
        antes = servicio.planilla("2026-12")
        with pytest.raises(ValueError):
            servicio.registrar(area, datos)
        servicio.actualizar()
        despues = servicio.planilla("2026-12")
        assert (antes.revision, antes.filas) == (despues.revision, despues.filas)

    def test_sustitucion(self, servicio):
        otro = ServicioEmpleados(Memoria(), servicio.catalogo)
        for s in (servicio, otro):
            s.cargar_demostracion()
            s.actualizar()
        assert otro.planilla("2026-12").filas == servicio.planilla("2026-12").filas

    def test_reutilizacion(self):
        g = Gerente("11223344", "Rosa", 6000, 1500)
        assert Gerente.aumentar is EmpleadoPlanilla.aumentar
        g.aumentar(10)
        assert g.calcular_bruto() == 8100 and g.parametros()["bono"] == 1500

    def test_polimorfismo(self, servicio):
        class Visitante(Practicante):
            codigo = "visitante"
            etiqueta = "Visitante"

            def calcular_salario(self):
                return self.centimos(Decimal(str(self.calcular_bruto())) * Decimal("0.90"))

        servicio.catalogo.registrar(Visitante)
        servicio.registrar("Visitas", dict(tipo="visitante", dni="10203040",
                          nombre="Prueba", parametros={"subvencion": 500}))
        servicio.actualizar()
        p = servicio.planilla("2026-12")
        assert (p.bruto, p.descuentos, p.total) == (500, 50, 450)

    @pytest.mark.parametrize("entrada,salida", [("2.675", 2.68), ("2.685", 2.68), ("2251.125", 2251.12)])
    def test_redondeo(self, entrada, salida):
        assert Empleado.centimos(Decimal(entrada)) == salida


@pytest.fixture(scope="class")
def raiz(tmp_path_factory):
    ruta = tmp_path_factory.mktemp("sesion") / "personal.db"
    c = CatalogoModalidades()
    app = AplicacionEscritorio(ServicioEmpleados(RepositorioSQLite(ruta, c), c), ruta, True)
    app.geometry("1100x760")
    try:
        yield app
    finally:
        app.destroy()


@pytest.fixture
def ventana(raiz, servicio):
    servicio.cargar_demostracion()
    raiz.servicio = servicio
    raiz.mostrar("resumen")
    raiz.update()
    yield raiz
    for widget in raiz.winfo_children():
        if isinstance(widget, (DialogoEmpleado, Tabla)):
            widget.destroy()


class TestPantallas:
    def test_duplicado(self, ventana):
        f = DialogoEmpleado(ventana)
        f.dni.set("70123456")
        f.nombre.set("Prueba")
        f.area.set("Ventas")
        f.parametros["sueldo_base"].set("1500")
        f.intentar(f.guardar)
        assert "DNI" in f.error.get() and len(ventana.servicio.empresa.todos()) == 4

    def test_cambio_modalidad(self, ventana):
        f = DialogoEmpleado(ventana)
        f.parametros["sueldo_base"].set("3250")
        f.tipo.set(Practicante.etiqueta)
        f.campos_modalidad()
        assert "subvencion" in f.parametros
        f.tipo.set(EmpleadoPlanilla.etiqueta)
        f.campos_modalidad()
        assert f.parametros["sueldo_base"].get() == "3250"

    def test_cierre(self, ventana):
        ventana.navegar("planillas")
        with patch("src.interfaz.messagebox.showinfo"):
            ventana.vista.archivar()
        ventana.navegar("historial")
        assert len(ventana.servicio.repositorio.planillas()) == 1

    def test_orden(self, ventana):
        tabla = Tabla(ventana, [("monto", "Neto", 160)])
        tabla.cargar([("a", (Componentes.dinero(1000),)), ("b", (Componentes.dinero(99.5),))])
        tabla.ordenar("monto")
        assert tabla.arbol.get_children() == ("b", "a")
        tabla.ordenar("monto")
        assert tabla.arbol.get_children() == ("a", "b")


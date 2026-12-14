"""El oráculo se calcula sin importar funciones de cálculo de las dos consolas."""
from decimal import Decimal as D, ROUND_HALF_EVEN
from importlib import import_module
import pytest
from src.modelos import EmpleadoPlanilla

DATOS = [
    ("00000001", "Ana", "planilla", "Ventas", {"sueldo_base": "1000.50"}),
    ("00000002", "Luis", "por_horas", "Soporte", {"horas": 161, "tarifa_hora": 15}),
    ("00000003", "Rosa", "gerente", "Ventas", {"sueldo_base": 6000, "bono": 1500}),
]
CLASE = dict(planilla="EmpleadoPlanilla", por_horas="EmpleadoPorHoras", gerente="Gerente")


@pytest.fixture(params=["base", "ext", "tasa", "bono"])
def par(request):
    variante = request.param
    suf = "" if variante == "base" else "_" + variante
    pr, oo = [import_module("comparativa." + m + suf) for m in ("sin_poo", "con_poo")]
    pr.empleados.clear()
    empresa = oo.Empresa("Ensayo")

    def alta(poo, datos):
        dni, nombre, tipo, area, valores = datos
        if poo:
            entidad = getattr(oo, CLASE[tipo])(dni, nombre, **valores)
            return empresa.registrar(area, entidad)
        return pr.registrar_empleado(dni, nombre, tipo, area, **valores)

    for fila in DATOS:
        assert alta(True, fila) and alta(False, fila)

    def neto(bruto, elegible=True):
        bruto = D(str(bruto)) + (200 if variante == "bono" and elegible else 0)
        factor = D("0.85") if variante == "tasa" else D("0.87")
        return (bruto * factor).quantize(D("0.01"), rounding=ROUND_HALF_EVEN)

    return pr, oo, empresa, alta, neto


@pytest.mark.parametrize("dni,ok", [("00000004", True), ("00000001", False), ("１２３４５６７８", None)])
def test_RF01(par, dni, ok):
    pr, _, empresa, alta, _ = par
    for poo in (False, True):
        datos = (dni, *DATOS[0][1:])
        if ok is None:
            with pytest.raises(ValueError):
                alta(poo, datos)
        else:
            assert alta(poo, datos) is ok
    assert len(empresa.todos()) == len(pr.empleados) == 3 + int(bool(ok))


@pytest.mark.parametrize("dni,nombre", [("00000001", "Ana"), ("12345678", None), ("", None)])
def test_RF02(par, dni, nombre):
    pr, _, empresa, _, _ = par
    a, b = pr.buscar_empleado(dni), empresa.buscar(dni)
    assert (a and a["nombre"]) == (b and b.nombre) == nombre


@pytest.mark.parametrize("horas", [159, 160, 161, -1, "0.5"])
def test_RF03(par, horas):
    pr, _, empresa, alta, neto = par
    fila = ("11112222", "T", "por_horas", "A", dict(horas=horas, tarifa_hora=15))
    for poo in (True, False):
        if horas in (-1, "0.5"):
            with pytest.raises(ValueError):
                alta(poo, fila)
        else:
            assert alta(poo, fila)
    if horas in (159, 160, 161):
        bruto = {159: "2385", 160: "2400", 161: "2418.75"}[horas]
        assert pr.calcular_salario(pr.empleados[-1]) == empresa.todos()[-1].calcular_salario() == neto(bruto, False)


@pytest.mark.parametrize("tasa", [0, 10, 100, 101])
def test_RF04(par, tasa):
    pr, _, empresa, _, neto = par
    for dni, base, fijo, mensual in [("00000001", "1000.50", 0, True),
                                     ("00000002", "2418.75", 0, False),
                                     ("00000003", "6000", 1500, True)]:
        obj = empresa.buscar(dni)
        for accion in (lambda: pr.aumentar_sueldo(dni, tasa), lambda: obj.aumentar(tasa)):
            if tasa in (0, 101):
                with pytest.raises(ValueError):
                    accion()
            else:
                accion()
        factor = 1 + D(tasa) / 100 if tasa in (10, 100) else 1
        assert pr.calcular_salario(pr.buscar_empleado(dni)) == obj.calcular_salario() == neto(D(base)*factor + fijo, mensual)


@pytest.mark.parametrize("area,n", [("vENTas", 2), ("Sin área", 0), ("", 0)])
def test_RF05(par, area, n):
    pr, _, empresa, _, _ = par
    a, b = pr.listar_por_area(area), empresa.listar_por_area(area)
    assert len(a) == len(b) == n
    assert [e["dni"] for e in a] == [e.dni for e in b]
    a.clear()
    b.clear()
    assert len(empresa.todos()) == len(pr.empleados) == 3


@pytest.mark.parametrize("caso", ["normal", "vacia", "rechazo"])
def test_RF06(par, caso):
    pr, oo, empresa, alta, neto = par
    total = neto("1000.50") + neto("2418.75", False) + neto(7500)
    if caso == "vacia":
        empresa = oo.Empresa("Vacía")
        pr.empleados.clear()
        total = D(0)
    elif caso == "rechazo":
        for poo in (True, False):
            with pytest.raises(ValueError):
                alta(poo, ("00000004", "X", "planilla", "X", dict(sueldo_base="NaN")))
    assert pr.generar_planilla() == oo.GestorPlanilla().generar(empresa.todos()) == total


@pytest.mark.parametrize("base", ["1000.50", "1002.50", "1004.50", "1006.50", "1008.50"])
def test_centimos(base):
    from comparativa import sin_poo, con_poo
    a = EmpleadoPlanilla("00000001", "X", base).calcular_salario()
    b = con_poo.EmpleadoPlanilla("00000001", "X", base).calcular_salario()
    c = sin_poo.calcular_salario(dict(tipo="planilla", sueldo_base=D(base)))
    assert a == b == c == (D(base) * D("0.87")).quantize(D("0.01"), rounding=ROUND_HALF_EVEN)
    if base == "1000.50":
        assert a == D("870.44")

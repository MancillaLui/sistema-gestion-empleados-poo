"""Métricas de mantenimiento y rendimiento del caso IS-282."""
import ast
from contextlib import redirect_stdout
from decimal import Decimal
from difflib import SequenceMatcher
from io import StringIO
import json
from pathlib import Path
import platform
import re
import runpy
from statistics import mean, median
from time import perf_counter_ns
import sqlite3
import tkinter
import radon
from radon.metrics import mi_visit
from radon.raw import analyze
from radon.visitors import ComplexityVisitor
from src.aplicacion import ServicioEmpleados
from src.modelos import CatalogoModalidades, Empresa
from src.planillas import GestorPlanilla

RAIZ = Path(__file__).resolve().parent


def metricas(texto):
    visita = ComplexityVisitor.from_code(texto)
    bloques = visita.functions + [m for c in visita.classes for m in c.methods]
    cc = [b.complexity for b in bloques]
    return dict(bloques=len(cc), media=round(mean(cc), 3), maxima=max(cc),
                mi=round(mi_visit(texto, True), 2), sloc=analyze(texto).sloc)


def elementos(texto):
    componentes, constantes = {}, {}
    for n in ast.parse(texto).body:
        if isinstance(n, (ast.ClassDef, ast.FunctionDef)):
            componentes[n.name] = ast.dump(n)
        elif isinstance(n, ast.Assign):
            constantes[ast.unparse(n.targets[0])] = ast.dump(n.value)
    return componentes, constantes


def cambios(base, variante):
    a, ka = elementos(base)
    b, kb = elementos(variante)
    altas = reemplazos = bajas = 0
    for op, i, j, k, l in SequenceMatcher(None, base.splitlines(), variante.splitlines(), autojunk=False).get_opcodes():
        if op == "equal":
            continue
        comunes = min(j - i, l - k)
        reemplazos += comunes
        altas += l - k - comunes
        bajas += j - i - comunes
    return dict(originales=len(a), modificados=[n for n in a if a[n] != b.get(n)],
                nuevos=sorted(b.keys() - a.keys()), constantes=[n for n in ka if ka[n] != kb.get(n)],
                altas=altas, reemplazos=reemplazos, bajas=bajas)


def ensayos():
    resultados = {}
    for nombre in ("sin_poo", "con_poo"):
        base = (RAIZ / "comparativa" / (nombre + ".py")).read_text(encoding="utf8")
        for exp, suf in (("Base", ""), ("E1", "_ext"), ("E2", "_tasa"), ("E3", "_bono")):
            ruta = RAIZ / "comparativa" / (nombre + suf + ".py")
            codigo = ruta.read_text(encoding="utf8")
            salida = StringIO()
            with redirect_stdout(salida):
                runpy.run_path(str(ruta), run_name="__main__")
            pagos = re.findall(r"(?m)^(\d{8}) .*?S/ +([0-9.]+)", salida.getvalue())
            filas = {dni: Decimal(n) for dni, n in pagos}
            tasa = Decimal("0.85" if exp == "E2" else "0.87")
            bono = 200 if exp == "E3" else 0
            referencia = {"70123456": 2750 + bono, "71234567": Decimal("2587.50"), "72345678": 7500 + bono}
            referencia = {dni: (monto*tasa).quantize(Decimal("0.01")) for dni, monto in referencia.items()}
            if exp == "E1":
                referencia["73456789"] = Decimal("1025.00")
            total = Decimal(re.search(r"Total planilla: S/ +([0-9.]+)", salida.getvalue())[1])
            assert filas == referencia and len(pagos) == len(referencia) and sum(filas.values()) == total
            resultados[nombre + "_" + exp] = dict(**metricas(codigo), **cambios(base, codigo),
                                                  pagos=filas, neto=total)
    return resultados


def rendimiento(n):
    empresa = Empresa()
    catalogo = CatalogoModalidades()
    datos = ServicioEmpleados.datos_demostracion(None)
    for i in range(n):
        _, registro = datos[i % 4]
        empleado = catalogo.crear(dict(registro, dni=f"{i:08d}"))
        empresa.registrar(f"Área {i%5}", empleado)
    gestor = GestorPlanilla()
    patron = gestor.generar(empresa, "2026-12")
    assert len(patron.filas) == n and patron.total == Decimal("12193.62") * (n // 4)
    tiempos = []
    for _ in range(10):
        inicio = perf_counter_ns()
        resultado = gestor.generar(empresa, "2026-12")
        tiempos.append((perf_counter_ns() - inicio) / 1_000_000)
        assert resultado.filas == patron.filas
    return dict(n=n, min=min(tiempos), mediana=median(tiempos), max=max(tiempos), ms=tiempos, neto=patron.total)


def ejecutar():
    entorno = dict(sistema=platform.platform(), procesador=platform.processor(), python=platform.python_version(),
                   tk=tkinter.TkVersion, sqlite=sqlite3.sqlite_version, radon=radon.__version__)
    rutas = [RAIZ / "main.py", *sorted((RAIZ / "src").glob("[!_]*.py"))]
    modulos = {p.name: metricas(p.read_text(encoding="utf8")) for p in rutas}
    return dict(entorno=entorno, modulos=modulos, experimentos=ensayos(),
                rendimiento=[rendimiento(n) for n in (100, 500, 1000)])


if __name__ == "__main__":
    print(json.dumps(ejecutar(), ensure_ascii=False, default=str, indent=2))

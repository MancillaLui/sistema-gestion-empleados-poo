"""Planillas inmutables, formatos de exportación y fechas locales."""

import csv
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from html import escape
from decimal import Decimal
from pathlib import Path
import re
from typing import Any

from .modelos import Empresa, Alcance, Destino


class Reloj:
    """Hora del caso en Perú (UTC-5)."""

    @staticmethod
    def ahora() -> str:
        return datetime.now(timezone(timedelta(hours=-5))).isoformat(timespec="seconds")

    @staticmethod
    def periodo() -> str:
        return Reloj.ahora()[:7]


@dataclass(frozen=True)
class FilaPlanilla:
    dni: str
    nombre: str
    area: str
    modalidad: str
    bruto: Decimal
    descuento: Decimal
    neto: Decimal


@dataclass(frozen=True)
class Planilla:
    """Fotografía de los pagos; cambios futuros no alteran sus filas."""

    empresa: str
    periodo: str
    alcance: str
    fecha: str
    revision: int
    filas: tuple[FilaPlanilla, ...]

    clase: str = "legado"

    @property
    def etiqueta(self) -> str:
        prefijo = {"area": "Área · ", "legado": "Histórico · "}
        return prefijo.get(self.clase, "") + self.alcance

    @property
    def bruto(self) -> Decimal:
        return sum((f.bruto for f in self.filas), Decimal("0.00"))

    @property
    def descuentos(self) -> Decimal:
        return sum((f.descuento for f in self.filas), Decimal("0.00"))

    @property
    def total(self) -> Decimal:
        return sum((f.neto for f in self.filas), Decimal("0.00"))

    def exportar(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def desde_datos(cls, datos: dict[str, Any]) -> "Planilla":
        def convertir(f):
            return FilaPlanilla(**{k: Decimal(str(v)) if k in {"neto", "descuento", "bruto"} else v
                                   for k, v in f.items()})
        return cls(datos["empresa"], datos["periodo"], datos["alcance"], datos["fecha"],
                   datos["revision"], tuple(convertir(f) for f in datos["filas"]), datos.get("clase", "legado"))


class GestorPlanilla:
    """Usa el contrato de Empleado sin discriminar por modalidad."""

    def generar(self, empresa: Empresa, periodo: str, area: Destino = Alcance.GLOBAL) -> Planilla:
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", periodo):
            raise ValueError("El período debe tener formato AAAA-MM, por ejemplo 2026-12.")
        filas = []
        for nombre, grupo in empresa.grupos(area):
            for empleado in grupo:
                bruto = empleado.centimos(empleado.calcular_bruto())
                neto = empleado.calcular_salario()
                filas.append(FilaPlanilla(empleado.dni, empleado.nombre, nombre,
                                          empleado.tipo(), bruto, bruto - neto, neto))
        filas.sort(key=lambda f: (f.area.casefold(), f.nombre.casefold()))
        global_ = area is Alcance.GLOBAL or not area
        return Planilla(empresa.razon_social, periodo, "Toda la empresa" if global_ else area,
                        Reloj.ahora(), empresa.revision, tuple(filas), "global" if global_ else "area")


class ExportadorPlanilla:
    """Exporta exactamente la fotografía visible, con salida UTF-8."""

    @staticmethod
    def celda(valor: Any) -> str:
        texto = str(valor)
        return "'" + texto if texto.lstrip().startswith(("=", "+", "-", "@")) else texto

    def csv(self, planilla: Planilla, ruta: Path) -> None:
        with ruta.open("w", newline="", encoding="utf-8-sig") as archivo:
            writer = csv.writer(archivo, delimiter=";")
            writer.writerow(["Período", "DNI", "Nombre", "Departamento", "Modalidad", "Bruto", "Descuento", "Neto"])
            for fila in planilla.filas:
                writer.writerow([planilla.periodo, self.celda(fila.dni), self.celda(fila.nombre),
                                 self.celda(fila.area), self.celda(fila.modalidad),
                                 f"{fila.bruto:.2f}", f"{fila.descuento:.2f}", f"{fila.neto:.2f}"])
            writer.writerow(["TOTAL", "", "", "", "", f"{planilla.bruto:.2f}",
                             f"{planilla.descuentos:.2f}", f"{planilla.total:.2f}"])

    def html(self, planilla: Planilla, ruta: Path) -> None:
        filas = "".join(
            f"<tr><td>{escape(f.dni)}</td><td>{escape(f.nombre)}</td><td>{escape(f.area)}</td>"
            f"<td>{escape(f.modalidad)}</td><td class='m'>{f.bruto:,.2f}</td>"
            f"<td class='m'>{f.descuento:,.2f}</td><td class='m'>{f.neto:,.2f}</td></tr>"
            for f in planilla.filas
        )
        documento = f"""<!doctype html><html lang="es"><meta charset="utf-8">
<title>Planilla {escape(planilla.periodo)} - {escape(planilla.empresa)}</title>
<style>
body{{font:17px 'Times New Roman',serif;color:#192d43;margin:44px}}small{{color:#62748b}}
h1{{font-size:28px;margin:8px 0}}h2{{font-size:16px;font-weight:400;color:#62748b}}
table{{border-collapse:collapse;width:100%;margin:28px 0}}th,td{{padding:12px 9px;text-align:left;border-bottom:1px solid #dde5ec}}
th{{background:#14294a;color:white}}.m{{text-align:right;font-variant-numeric:tabular-nums}}
tbody tr:nth-child(even){{background:#f2f6fb}}tfoot{{font-weight:700;background:#deebfa;border-top:2px solid #14294a}}.nota{{font-size:12px;color:#62748b}}
@page{{size:A4 landscape;margin:15mm}}@media print{{body{{margin:0}}button{{display:none}}tr{{break-inside:avoid}}tfoot{{display:table-row-group}}thead{{display:table-header-group}}}}
button{{float:right;background:#174581;color:white;border:0;padding:12px 22px;font:inherit;cursor:pointer}}
td{{overflow-wrap:anywhere}}.m{{white-space:nowrap}}
</style><button onclick="window.print()">Imprimir o guardar PDF</button><small>GESTIÓN DE PERSONAL &nbsp; / &nbsp; REMUNERACIONES</small>
<h1>{escape(planilla.empresa)}</h1><h2>Planilla de remuneraciones · {escape(planilla.periodo)} · {escape(planilla.etiqueta)}</h2>
<p>{len(planilla.filas)} trabajadores · Generada: {escape(planilla.fecha[:19].replace('T',' '))} (Perú)</p>
<table><thead><tr><th>DNI</th><th>Trabajador</th><th>Departamento</th><th>Modalidad</th><th class="m">Bruto S/</th><th class="m">Descuento S/</th><th class="m">Neto S/</th></tr></thead>
<tbody>{filas}</tbody><tfoot><tr><td colspan="4">TOTAL PLANILLA</td><td class="m">{planilla.bruto:,.2f}</td><td class="m">{planilla.descuentos:,.2f}</td><td class="m">{planilla.total:,.2f}</td></tr></tfoot></table>
<p class="nota">Caso académico: descuento ilustrativo del 13 %; jornada regular de 160 h; recargo del 25 % por hora extra; practicantes sin descuento. Los importes se expresan en soles. El período etiqueta una fotografía de los parámetros actuales; no calcula asistencia histórica.</p>
<p class="nota">Revisión {planilla.revision} · Documento académico con datos de la fecha de generación.</p></html>"""
        ruta.write_text(documento, encoding="utf-8")

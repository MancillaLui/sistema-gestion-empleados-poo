"""Planillas inmutables, formatos de exportación y fechas locales."""

import csv
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from html import escape
from math import fsum
from pathlib import Path
import re
from typing import Any

from .modelos import Empresa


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
    bruto: float
    descuento: float
    neto: float


@dataclass(frozen=True)
class Planilla:
    """Fotografía de los pagos; cambios futuros no alteran sus filas."""

    empresa: str
    periodo: str
    alcance: str
    fecha: str
    revision: int
    filas: tuple[FilaPlanilla, ...]

    @property
    def bruto(self) -> float:
        return round(fsum(f.bruto for f in self.filas), 2)

    @property
    def descuentos(self) -> float:
        return round(fsum(f.descuento for f in self.filas), 2)

    @property
    def total(self) -> float:
        return round(fsum(f.neto for f in self.filas), 2)

    def exportar(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def desde_datos(cls, datos: dict[str, Any]) -> "Planilla":
        return cls(datos["empresa"], datos["periodo"], datos["alcance"], datos["fecha"],
                   datos["revision"], tuple(FilaPlanilla(**f) for f in datos["filas"]))


class GestorPlanilla:
    """Usa el contrato de Empleado sin discriminar por modalidad."""

    def generar(self, empresa: Empresa, periodo: str, area: str = "") -> Planilla:
        if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", periodo):
            raise ValueError("El período debe tener formato AAAA-MM, por ejemplo 2026-12.")
        empleados = empresa.listar_por_area(area) if area else empresa.todos()
        filas = tuple(FilaPlanilla(
            e.dni, e.nombre, empresa.area_de(e.dni), e.tipo(),
            e.centimos(e.calcular_bruto()), e.descuento(), e.calcular_salario(),
        ) for e in sorted(empleados, key=lambda e: (empresa.area_de(e.dni).casefold(), e.nombre.casefold())))
        return Planilla(empresa.razon_social, periodo, area or "Toda la empresa", Reloj.ahora(), empresa.revision, filas)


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
@page{{size:A4 landscape;margin:15mm}}@media print{{body{{margin:0}}tr{{break-inside:avoid}}thead{{display:table-header-group}}}}
</style><small>GESTIÓN DE PERSONAL &nbsp; / &nbsp; REMUNERACIONES</small>
<h1>{escape(planilla.empresa)}</h1><h2>Planilla de remuneraciones · {escape(planilla.periodo)} · {escape(planilla.alcance)}</h2>
<p>{len(planilla.filas)} trabajadores · Generada: {escape(planilla.fecha[:19].replace('T',' '))} (Perú)</p>
<table><thead><tr><th>DNI</th><th>Trabajador</th><th>Departamento</th><th>Modalidad</th><th class="m">Bruto S/</th><th class="m">Descuento S/</th><th class="m">Neto S/</th></tr></thead>
<tbody>{filas}</tbody><tfoot><tr><td colspan="4">TOTAL PLANILLA</td><td class="m">{planilla.bruto:,.2f}</td><td class="m">{planilla.descuentos:,.2f}</td><td class="m">{planilla.total:,.2f}</td></tr></tfoot></table>
<p class="nota">Caso académico: descuento ilustrativo del 13 %; jornada regular de 160 h; recargo del 25 % por hora extra; practicantes sin descuento. Los importes se expresan en soles. El período etiqueta una fotografía de los parámetros actuales; no calcula asistencia histórica.</p>
<p class="nota">Revisión {planilla.revision} · Documento académico con datos de la fecha de generación.</p></html>"""
        ruta.write_text(documento, encoding="utf-8")

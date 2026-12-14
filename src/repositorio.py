"""Repositorio abstracto y persistencia SQLite transaccional."""

from typing import Protocol
from decimal import Decimal
from uuid import uuid4
from contextlib import closing
import json
from pathlib import Path
import sqlite3
from typing import Any

from .modelos import CatalogoModalidades, Empresa
from .planillas import Planilla, Reloj


class ConflictoEdicion(ValueError):
    """Otra ventana guardó cambios posteriores a la carga del agregado."""


class RepositorioPersonal(Protocol):
    def cargar(self) -> Empresa:
        ...

    def guardar(self, empresa: Empresa, accion: str, detalle: str) -> None:
        ...


class RepositorioPlanillas(Protocol):
    def guardar_planilla(self, planilla: Planilla) -> int:
        ...

    def planillas(self) -> list[dict[str, Any]]:
        ...

    def obtener_planilla(self, identificador: int) -> Planilla:
        ...


class RepositorioAuditoria(Protocol):
    def historial(self) -> list[dict[str, Any]]:
        ...

    def respaldo(self, destino: Path) -> None:
        ...


class RepositorioSQLite(RepositorioPersonal, RepositorioPlanillas, RepositorioAuditoria):
    """Una transacción por operación y control optimista de revisiones."""

    def __init__(self, ruta: Path, catalogo: CatalogoModalidades) -> None:
        self.ruta = ruta.resolve()
        self.catalogo = catalogo
        self.ruta.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._conectar()) as conexion, conexion:
            version = conexion.execute("PRAGMA user_version").fetchone()[0]
            if version == 2:
                return
            if version not in (0, 1):
                raise ValueError("Versión de datos no compatible. Actualiza la aplicación.")
            if version == 1:
                copia = self.ruta.with_suffix(f".v1-{uuid4().hex}.bak")
                self.respaldo(copia)
                conexion.execute("BEGIN IMMEDIATE")
                if conexion.execute("PRAGMA user_version").fetchone()[0] != 1:
                    return
                conexion.execute("ALTER TABLE planillas RENAME TO cortes_v1")
            else:
                conexion.execute("BEGIN IMMEDIATE")
            esquema = """
                CREATE TABLE IF NOT EXISTS configuracion (
                    id INTEGER PRIMARY KEY CHECK(id=1), razon_social TEXT NOT NULL,
                    revision INTEGER NOT NULL DEFAULT 0);
                INSERT OR IGNORE INTO configuracion VALUES(1, 'Comercial Huamanga S.A.C.', 0);
                CREATE TABLE IF NOT EXISTS departamentos (nombre TEXT PRIMARY KEY);
                CREATE TABLE IF NOT EXISTS empleados (
                    dni TEXT PRIMARY KEY, nombre TEXT NOT NULL, tipo TEXT NOT NULL,
                    area TEXT NOT NULL REFERENCES departamentos(nombre), parametros TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS actividad (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, fecha TEXT NOT NULL,
                    accion TEXT NOT NULL, detalle TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS planillas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT, periodo TEXT NOT NULL,
                    alcance TEXT NOT NULL, fecha TEXT NOT NULL, trabajadores INTEGER NOT NULL,
                    total TEXT NOT NULL, datos TEXT NOT NULL,
                    clase TEXT NOT NULL CHECK(clase IN ('global','area','legado')));
            """
            for sentencia in esquema.split(";"):
                if sentencia.strip():
                    conexion.execute(sentencia)
            if version == 1:
                # Se mantiene el JSON original. No se infiere un alcance histórico ambiguo.
                conexion.execute("""
                    INSERT INTO planillas
                    SELECT id,periodo,alcance,fecha,trabajadores,CAST(total AS TEXT),datos,'legado'
                    FROM cortes_v1""")
                conexion.execute("DROP TABLE cortes_v1")
            conexion.execute("PRAGMA user_version=2")

    def _conectar(self) -> sqlite3.Connection:
        conexion = sqlite3.connect(self.ruta, timeout=10)
        conexion.row_factory = sqlite3.Row
        conexion.execute("PRAGMA foreign_keys=ON")
        return conexion

    def cargar(self) -> Empresa:
        with closing(self._conectar()) as conexion:
            conexion.execute("BEGIN")
            config = conexion.execute("SELECT * FROM configuracion WHERE id=1").fetchone()
            empresa = Empresa(config["razon_social"], config["revision"])
            for fila in conexion.execute("SELECT nombre FROM departamentos ORDER BY nombre"):
                empresa.crear_departamento(fila["nombre"])
            for fila in conexion.execute("SELECT * FROM empleados ORDER BY rowid"):
                datos = dict(fila)
                datos["parametros"] = json.loads(datos["parametros"], parse_float=Decimal)
                empresa.registrar(datos["area"], self.catalogo.crear(datos))
            return empresa

    def _revision(self, conexion: sqlite3.Connection, esperada: int) -> None:
        actual = conexion.execute("SELECT revision FROM configuracion WHERE id=1").fetchone()[0]
        if actual != esperada:
            raise ConflictoEdicion("Los datos cambiaron en otra ventana. Actualiza la vista y repite la operación.")

    def guardar(self, empresa: Empresa, accion: str, detalle: str) -> None:
        with closing(self._conectar()) as conexion, conexion:
            conexion.execute("BEGIN IMMEDIATE")
            self._revision(conexion, empresa.revision)
            conexion.execute("DELETE FROM empleados")
            conexion.execute("DELETE FROM departamentos")
            for departamento in empresa.departamentos():
                conexion.execute("INSERT INTO departamentos VALUES(?)", (departamento.nombre,))
                for empleado in departamento.empleados():
                    conexion.execute("INSERT INTO empleados VALUES(?,?,?,?,?)", (
                        empleado.dni, empleado.nombre, empleado.codigo, departamento.nombre,
                        json.dumps(empleado.parametros(), ensure_ascii=False, default=str),
                    ))
            conexion.execute("UPDATE configuracion SET razon_social=?,revision=revision+1 WHERE id=1", (empresa.razon_social,))
            conexion.execute("INSERT INTO actividad(fecha,accion,detalle) VALUES(?,?,?)", (Reloj.ahora(), accion, detalle))
        empresa.revision += 1

    def guardar_planilla(self, planilla: Planilla) -> int:
        if not planilla.filas:
            raise ValueError("No se puede archivar una planilla vacía.")
        with closing(self._conectar()) as conexion, conexion:
            conexion.execute("BEGIN IMMEDIATE")
            self._revision(conexion, planilla.revision)
            anterior = conexion.execute("SELECT datos FROM planillas WHERE periodo=? AND alcance=? AND clase=? ORDER BY id DESC LIMIT 1",
                                        (planilla.periodo, planilla.alcance, planilla.clase)).fetchone()
            if anterior:
                previo = Planilla.desde_datos(json.loads(anterior["datos"], parse_float=Decimal))
                if previo.filas == planilla.filas and previo.empresa == planilla.empresa:
                    raise ValueError("Ya existe una planilla idéntica para ese período y alcance.")
            cursor = conexion.execute("INSERT INTO planillas(periodo,alcance,fecha,trabajadores,total,datos,clase) VALUES(?,?,?,?,?,?,?)", (
                planilla.periodo, planilla.alcance, planilla.fecha, len(planilla.filas), str(planilla.total),
                json.dumps(planilla.exportar(), ensure_ascii=False, default=str), planilla.clase,
            ))
            conexion.execute("INSERT INTO actividad(fecha,accion,detalle) VALUES(?,?,?)", (
                Reloj.ahora(), "Planilla archivada", f"{planilla.periodo} · {planilla.etiqueta} · S/ {planilla.total:.2f}",
            ))
            return int(cursor.lastrowid)

    def planillas(self) -> list[dict[str, Any]]:
        with closing(self._conectar()) as conexion:
            return [dict(f, total=Decimal(f["total"])) for f in conexion.execute(
                "SELECT id,periodo,alcance,clase,fecha,trabajadores,total FROM planillas ORDER BY id DESC")]

    def obtener_planilla(self, identificador: int) -> Planilla:
        with closing(self._conectar()) as conexion:
            fila = conexion.execute("SELECT datos FROM planillas WHERE id=?", (identificador,)).fetchone()
            if fila is None:
                raise ValueError("La planilla seleccionada no existe.")
            return Planilla.desde_datos(json.loads(fila["datos"], parse_float=Decimal))

    def historial(self) -> list[dict[str, Any]]:
        with closing(self._conectar()) as conexion:
            return [dict(f) for f in conexion.execute("SELECT * FROM actividad ORDER BY id DESC LIMIT 500")]

    def respaldo(self, destino: Path) -> None:
        if destino.resolve() == self.ruta:
            raise ValueError("Selecciona un archivo distinto de la base de datos activa.")
        with closing(self._conectar()) as origen, closing(sqlite3.connect(destino)) as copia:
            origen.backup(copia)

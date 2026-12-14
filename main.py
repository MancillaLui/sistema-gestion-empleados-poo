"""Punto de entrada de la aplicación gráfica orientada a objetos."""

import argparse
import sys
import logging
from pathlib import Path
import tkinter as tk
from tkinter import messagebox

from src.aplicacion import ServicioEmpleados
from src.interfaz import AplicacionEscritorio
from src.modelos import CatalogoModalidades
from src.repositorio import RepositorioSQLite


class Arranque:
    """Compone las dependencias concretas en un único punto de entrada."""

    def ejecutar(self, argumentos=None, directorio=None) -> None:
        parser = argparse.ArgumentParser(description="Huamanga · Gestión de empleados POO")
        parser.add_argument("--demo", action="store_true", help="Abrir datos ficticios en una base separada.")
        parser.add_argument("--datos", type=Path, help="Ruta alternativa para la base SQLite.")
        opciones = parser.parse_args(argumentos)
        raiz = Path(sys.executable if getattr(sys, "frozen", False) else __file__).resolve().parent
        carpeta = opciones.datos.parent if opciones.datos else (directorio or raiz) / "datos"
        try:
            carpeta.mkdir(parents=True, exist_ok=True)
            logging.basicConfig(filename=carpeta / "aplicacion.log", encoding="utf-8", level=logging.WARNING,
                            format="%(asctime)s %(levelname)s %(message)s")
            ruta = opciones.datos or carpeta / ("demostracion.sqlite3" if opciones.demo else "huamanga.sqlite3")
            catalogo = CatalogoModalidades()
            repositorio = RepositorioSQLite(ruta, catalogo)
            servicio = ServicioEmpleados(repositorio, catalogo)
            if opciones.demo and servicio.empresa.revision == 0:
                servicio.cargar_demostracion()
            app = AplicacionEscritorio(servicio, ruta.resolve(), opciones.demo)
            app.mainloop()
        except Exception:
            logging.exception("No se pudo iniciar el sistema")
            raiz_error = tk.Tk()
            raiz_error.withdraw()
            messagebox.showerror("No se pudo iniciar Huamanga", f"Consulta el registro de errores:\n{carpeta / 'aplicacion.log'}", parent=raiz_error)
            raiz_error.destroy()
            raise


if __name__ == "__main__":
    Arranque().ejecutar()

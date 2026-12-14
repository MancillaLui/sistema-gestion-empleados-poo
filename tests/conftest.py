"""Una sola raíz Tcl/Tk para toda la sesión de pruebas gráficas."""
import pytest
from src.interfaz import AplicacionEscritorio
from src.modelos import CatalogoModalidades
from src.aplicacion import ServicioEmpleados
from src.repositorio import RepositorioSQLite


@pytest.fixture(scope="session")
def raiz(tmp_path_factory):
    ruta = tmp_path_factory.mktemp("sesion") / "personal.db"
    c = CatalogoModalidades()
    app = AplicacionEscritorio(ServicioEmpleados(RepositorioSQLite(ruta, c), c), ruta, True)
    app.geometry("1100x760")
    try:
        yield app
    finally:
        app.destroy()

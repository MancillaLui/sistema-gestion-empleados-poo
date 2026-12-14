from pathlib import Path
import ast, tempfile, runpy, io, re
from contextlib import redirect_stdout
from radon.raw import analyze
from radon.metrics import h_visit
from radon.visitors import ComplexityVisitor
from radon.metrics import mi_visit
from main import CatalogoModalidades, ServicioEmpleados, RepositorioSQLite
root=Path(__file__).resolve().parent
for f in [root/'main.py',*sorted((root/'src').glob('*.py')),*sorted((root/'comparativa').glob('*.py'))]:
    code=f.read_text(encoding='utf-8-sig')
    v=ComplexityVisitor.from_code(code)
    blocks=v.functions+[m for c in v.classes for m in c.methods]
    if blocks:
        print(f.name,len(blocks),round(sum(m.complexity for m in blocks)/len(blocks),2),max(m.complexity for m in blocks),round(mi_visit(code,True),2),analyze(code).sloc,round(h_visit(code).total.effort,2))
def comparar_filas(texto, ampliada=False):
    esperados = {"70123456":2392.50, "71234567":2251.12, "72345678":6525.0}
    if ampliada:
        esperados["73456789"] = 1025.0
    pagos = re.findall(r"(?m)^(\d{8}) .*?S/ +([0-9.]+)", texto)
    assert len(pagos) == len(esperados)
    assert {dni:float(neto) for dni, neto in pagos} == esperados


for name in ('sin_poo' ,'con_poo'):
    base=root/'comparativa'/name
    def components(suffix):
        return {n.name:ast.dump(n) for n in ast.parse(Path(str(base)+suffix+'.py').read_text(encoding='utf8')).body if isinstance(n,(ast.ClassDef,ast.FunctionDef)) and n.name!='main'}
    old,new=components(''),components('_ext')
    print(name,len(old),[n for n in old if new.get(n)!=old[n]])
    stream=io.StringIO()
    with redirect_stdout(stream):
        runpy.run_path(str(base)+'.py',run_name='__main__')
    print(stream.getvalue(),end='')
    comparar_filas(stream.getvalue())
    assert re.findall(r"Total planilla: S/ +([0-9.]+)",stream.getvalue())==['11168.62']
    assert sum(new.get(n)!=old[n] for n in old)==(4 if name=='sin_poo' else 0)
    env=runpy.run_path(str(base)+'_ext.py')
    if name=='sin_poo':
        for area,data in ServicioEmpleados.datos_demostracion(None):
            env['registrar_empleado'](data['dni'],data['nombre'],data['tipo'],area,**data['parametros'])
        stream=io.StringIO()
        with redirect_stdout(stream):
            total=env['generar_planilla']()
    else:
        e=env['Empresa']('Comercial Huamanga S.A.C.')
        for area,kind,dni,n,*args in [('Ventas','EmpleadoPlanilla','70123456','Ana Quispe',2750),('Soporte','EmpleadoPorHoras','71234567','Luis Huamán',170,15),('Ventas','Gerente','72345678','Rosa Cárdenas',6000,1500),('Soporte','Practicante','73456789','José Rojas',1025)]:
            e.registrar(area,env[kind](dni,n,*args))
        stream=io.StringIO()
        with redirect_stdout(stream):
            total=env['GestorPlanilla']().generar(e.todos())
    print(stream.getvalue(),end="")
    comparar_filas(stream.getvalue(),True)
    assert round(total,2)==12193.62
with tempfile.TemporaryDirectory() as folder:
    c=CatalogoModalidades()
    s=ServicioEmpleados(RepositorioSQLite(Path(folder)/'prueba.db',c),c)
    s.cargar_demostracion()
    plan=s.planilla('2026-12')
    print(plan.filas,plan.bruto,plan.descuentos,plan.total)
    assert plan.total==12193.62
    assert {f.dni:f.neto for f in plan.filas}=={'70123456':2392.50,'71234567':2251.12,'72345678':6525,'73456789':1025}
    assert (plan.bruto,plan.descuentos)==(13862.50,1668.88)
print("Comprobaciones de planilla y extensión superadas.")

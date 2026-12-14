# Sistema de gestión de empleados - versión SIN POO (procedimental)
empleados = []
from decimal import Decimal, ROUND_HALF_EVEN, InvalidOperation

TASA_DESCUENTO = Decimal("0.13")  # valor ilustrativo de descuento previsional


def importe(valor):
    try:
        x = Decimal(str(valor).strip().replace(",", "."))
    except InvalidOperation:
        raise ValueError("Número inválido") from None
    if not x.is_finite() or not 0 <= x <= 1_000_000_000:
        raise ValueError("Fuera de intervalo")
    return x


def centimos(x):
    return x.quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)


def incrementar(base, porcentaje):
    tasa = importe(porcentaje)
    if not 0 < tasa <= 100:
        raise ValueError("Porcentaje inválido")
    return importe(centimos(base * (1 + tasa / 100)))


def identidad(dni, nombre):
    if len(dni) != 8 or not dni.isascii() or not dni.isdigit() or not nombre.strip():
        raise ValueError("Identidad inválida")


def jornada(horas):
    valor = importe(horas)
    if valor != int(valor):
        raise ValueError("Horas inválidas")
    return int(valor)


def registrar_empleado(dni, nombre, tipo, area, sueldo_base=0,
                       horas=0, tarifa_hora=0, bono=0, subvencion=0):
    identidad(dni, nombre)
    if not area.strip():
        raise ValueError("Área vacía")
    sueldo_base, horas = importe(sueldo_base), jornada(horas)
    tarifa_hora, bono = importe(tarifa_hora), importe(bono)
    for e in empleados:
        if e["dni"] == dni:
            print("Error: el DNI ya está registrado")
            return False
    if tipo not in ("planilla", "por_horas", "gerente", "practicante"):
        print("Error: tipo de empleado no válido")
        return False
    empleados.append({"dni": dni, "nombre": nombre, "tipo": tipo,
                      "area": area, "sueldo_base": sueldo_base,
                      "horas": horas, "tarifa_hora": tarifa_hora,
                      "bono": bono, "subvencion": importe(subvencion)})
    return True


def calcular_salario(e):
    if e["tipo"] == "practicante":
        return centimos(e["subvencion"])
    if e["tipo"] == "planilla":
        bruto = e["sueldo_base"]
    elif e["tipo"] == "por_horas":
        if e["horas"] > 160:
            extra = (e["horas"] - 160) * e["tarifa_hora"] * Decimal("1.25")
            bruto = 160 * e["tarifa_hora"] + extra
        else:
            bruto = e["horas"] * e["tarifa_hora"]
    elif e["tipo"] == "gerente":
        bruto = e["sueldo_base"] + e["bono"]
    else:
        raise ValueError("Tipo inválido")
    return centimos(bruto * (1 - TASA_DESCUENTO))


def buscar_empleado(dni):
    for e in empleados:
        if e["dni"] == dni:
            return e
    return None


def aumentar_sueldo(dni, porcentaje):
    e = buscar_empleado(dni)
    if e is None:
        return False
    if e["tipo"] == "planilla" or e["tipo"] == "gerente":
        e["sueldo_base"] = incrementar(e["sueldo_base"], porcentaje)
    elif e["tipo"] == "por_horas":
        e["tarifa_hora"] = incrementar(e["tarifa_hora"], porcentaje)
    elif e["tipo"] == "practicante":
        e["subvencion"] = incrementar(e["subvencion"], porcentaje)
    return True


def listar_por_area(area):
    resultado = []
    for e in empleados:
        if e["area"].strip().casefold() == area.strip().casefold():
            resultado.append(e.copy())
    return resultado


def generar_planilla():
    total = Decimal("0.00")
    for e in empleados:
        neto = calcular_salario(e)
        if e["tipo"] == "planilla":
            etiqueta = "Planilla"
        elif e["tipo"] == "por_horas":
            etiqueta = "Por horas"
        elif e["tipo"] == "practicante":
            etiqueta = "Practicante"
        else:
            etiqueta = "Gerente"
        print(f"{e['dni']} | {e['nombre']:<16} | {etiqueta:<9} | S/ {neto:>9.2f}")
        total += neto
    print(f"Total planilla: S/ {total:.2f}")
    return total


if __name__ == "__main__":
    registrar_empleado("70123456", "Ana Quispe", "planilla", "Ventas", sueldo_base=2500)
    registrar_empleado("71234567", "Luis Huamán", "por_horas", "Soporte", horas=170, tarifa_hora=15)
    registrar_empleado("72345678", "Rosa Cárdenas", "gerente", "Ventas", sueldo_base=6000, bono=1500)
    aumentar_sueldo("70123456", 10)
    registrar_empleado("73456789", "José Rojas", "practicante", "Soporte", subvencion=1025)
    generar_planilla()

# Sistema de gestión de empleados - versión SIN POO (procedimental)
empleados = []
TASA_DESCUENTO = 0.13  # valor ilustrativo de descuento previsional


def registrar_empleado(dni, nombre, tipo, area, sueldo_base=0.0,
                       horas=0, tarifa_hora=0.0, bono=0.0, subvencion=0.0):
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
                      "bono": bono, "subvencion": subvencion})
    return True


def calcular_salario(e):
    if e["tipo"] == "planilla":
        bruto = e["sueldo_base"]
    elif e["tipo"] == "por_horas":
        if e["horas"] > 160:
            extra = (e["horas"] - 160) * e["tarifa_hora"] * 1.25
            bruto = 160 * e["tarifa_hora"] + extra
        else:
            bruto = e["horas"] * e["tarifa_hora"]
    elif e["tipo"] == "gerente":
        bruto = e["sueldo_base"] + e["bono"]
    elif e["tipo"] == "practicante":
        return round(e["subvencion"], 2)
    else:
        bruto = 0.0
    return round(bruto * (1 - TASA_DESCUENTO), 2)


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
        e["sueldo_base"] *= (1 + porcentaje / 100)
    elif e["tipo"] == "por_horas":
        e["tarifa_hora"] *= (1 + porcentaje / 100)
    elif e["tipo"] == "practicante":
        e["subvencion"] *= (1 + porcentaje / 100)
    return True


def listar_por_area(area):
    resultado = []
    for e in empleados:
        if e["area"] == area:
            resultado.append(e)
    return resultado


def generar_planilla():
    total = 0.0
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
    generar_planilla()

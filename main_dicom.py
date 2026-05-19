from procesador_dicom import ProcesadorDICOM


def validar_opcion(mensaje, opciones):
    while True:
        entrada = input(mensaje).strip()
        if entrada in opciones:
            return entrada
        print(f"  Opción no válida. Opciones: {opciones}")


def cabecera():
    print("\n" + "╔" + "═"*50 + "╗")
    print("║   PROCESADOR DICOM — Informática Médica        ║")
    print("║   UdeA · Bioingeniería · Informática II        ║")
    print("╚" + "═"*50 + "╝")


def menu_principal():
    cabecera()
    proc = ProcesadorDICOM()
    opciones = ['0', '1', '2', '3', '4', '5', '6', '7']

    while True:
        print("\n" + "═"*52)
        print("  MENÚ PRINCIPAL")
        print("═"*52)
        print("  1. Cargar directorio DICOM")
        print("  2. Extraer metadatos → DataFrame")
        print("  3. Calcular intensidad promedio (NumPy)")
        print("  4. Procesar imágenes con OpenCV")
        print("  5. Mostrar DataFrame completo")
        print("  6. Resumen estadístico del DataFrame")
        print("  7. Exportar metadatos a CSV")
        print("  0. Salir")
        op = validar_opcion("  Opción: ", opciones)

        if op == '1':
            directorio = input("  Ruta del directorio DICOM: ").strip()
            proc.cargar_directorio(directorio)

        elif op == '2':
            proc.extraer_metadatos()

        elif op == '3':
            proc.calcular_intensidad()

        elif op == '4':
            salida = input("  Directorio de salida [Enter = 'resultados_opencv']: ").strip()
            salida = salida if salida else "resultados_opencv"
            proc.procesar_imagenes(salida)

        elif op == '5':
            proc.mostrar_dataframe()

        elif op == '6':
            proc.resumen()

        elif op == '7':
            ruta = input("  Nombre del CSV [Enter = 'metadatos_dicom.csv']: ").strip()
            ruta = ruta if ruta else "metadatos_dicom.csv"
            proc.exportar_csv(ruta)

        elif op == '0':
            print("\n  Hasta luego.\n")
            break


if __name__ == "__main__":
    menu_principal()

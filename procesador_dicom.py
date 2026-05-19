import os
import numpy as np
import pandas as pd
import cv2
import pydicom
from pydicom.errors import InvalidDicomError


# ─────────────────────────────────────────────
#  CLASE ProcesadorDICOM
# ─────────────────────────────────────────────

class ProcesadorDICOM:
    """
    Encapsula la lectura, extracción de metadatos, análisis numérico
    y procesamiento de imágenes de archivos DICOM.

    Flujo principal:
        1. cargar_directorio()   → escanea y carga archivos .dcm
        2. extraer_metadatos()   → construye el DataFrame
        3. calcular_intensidad() → añade columna IntensidadPromedio
        4. procesar_imagenes()   → normalización, ecualización, Canny
    """

    # Tags DICOM que se extraen (nombre legible → tag keyword)
    TAGS = {
        "PatientID"          : "PatientID",
        "PatientName"        : "PatientName",
        "StudyInstanceUID"   : "StudyInstanceUID",
        "StudyDescription"   : "StudyDescription",
        "StudyDate"          : "StudyDate",
        "Modality"           : "Modality",
        "Rows"               : "Rows",
        "Columns"            : "Columns",
    }

    # Umbrales Canny justificados:
    #   - threshold1=50 : detecta bordes suaves (útil en tejidos de baja densidad)
    #   - threshold2=150: confirma bordes fuertes (estructuras óseas o de alto contraste)
    #   Relación 1:3 recomendada por Canny para reducir bordes falsos.
    CANNY_T1 = 50
    CANNY_T2 = 150

    def __init__(self):
        self.datasets   = []   # lista de pydicom.Dataset
        self.rutas      = []   # ruta de cada archivo cargado
        self.df         = pd.DataFrame()

    # ── Carga de archivos ──────────────────────────────────────────────

    def cargar_directorio(self, directorio):
        """
        Escanea 'directorio' recursivamente, carga todos los archivos DICOM
        válidos con pydicom.dcmread() y descarta los que no lo sean.

        Parámetros
        ----------
        directorio : str
            Ruta al directorio que contiene los archivos DICOM.
        """
        if not os.path.isdir(directorio):
            print(f"   El directorio '{directorio}' no existe.")
            return

        self.datasets.clear()
        self.rutas.clear()
        cargados = 0
        errores  = 0

        print(f"\n  Escaneando: {directorio}")

        for raiz, _, archivos in os.walk(directorio):
            for nombre in archivos:
                ruta = os.path.join(raiz, nombre)
                try:
                    ds = pydicom.dcmread(ruta)
                    self.datasets.append(ds)
                    self.rutas.append(ruta)
                    cargados += 1
                except InvalidDicomError:
                    errores += 1
                except Exception as e:
                    print(f"   Error inesperado en '{nombre}': {e}")
                    errores += 1

        print(f"  Archivos cargados  : {cargados}")
        print(f"  Archivos omitidos  : {errores}")

    # ── Extracción de metadatos ────────────────────────────────────────

    def extraer_metadatos(self):
        """
        Extrae los tags definidos en TAGS de cada dataset cargado y los
        almacena en self.df. Los tags ausentes quedan como NaN.
        """
        if not self.datasets:
            print("   No hay archivos cargados. Ejecute cargar_directorio() primero.")
            return

        registros = []
        for ruta, ds in zip(self.rutas, self.datasets):
            fila = {"ArchivoOrigen": os.path.basename(ruta)}
            for nombre_col, keyword in self.TAGS.items():
                try:
                    valor = getattr(ds, keyword, None)
                    # PatientName devuelve un objeto especial; convertir a str
                    fila[nombre_col] = str(valor) if valor is not None else np.nan
                except Exception:
                    fila[nombre_col] = np.nan
            registros.append(fila)

        self.df = pd.DataFrame(registros)
        print(f"\n   DataFrame construido: {self.df.shape[0]} filas × {self.df.shape[1]} columnas")
        print(self.df.to_string(index=False))

    # ── Intensidad promedio con NumPy ──────────────────────────────────

    def calcular_intensidad(self):
        """
        Para cada dataset, intenta acceder a pixel_array y calcula el
        valor promedio de intensidad. Añade la columna 'IntensidadPromedio'
        al DataFrame.
        """
        if self.df.empty:
            print("   DataFrame vacío. Ejecute extraer_metadatos() primero.")
            return

        intensidades = []
        for ds in self.datasets:
            try:
                arr = ds.pixel_array.astype(np.float64)
                intensidades.append(round(np.mean(arr), 4))
            except Exception:
                intensidades.append(np.nan)

        self.df["IntensidadPromedio"] = intensidades
        n_ok  = self.df["IntensidadPromedio"].notna().sum()
        n_nan = self.df["IntensidadPromedio"].isna().sum()
        print(f"\n   IntensidadPromedio calculada: {n_ok} imágenes procesadas, {n_nan} sin píxeles.")

    # ── Procesamiento con OpenCV ───────────────────────────────────────

    def procesar_imagenes(self, directorio_salida="resultados_opencv"):
        """
        Para cada dataset con pixel_array disponible:
          1. Normaliza a uint8 [0-255]
          2. Ecualiza el histograma (cv2.equalizeHist)
          3. Detecta bordes con Canny
          4. Guarda ecualizada y bordes como .png

        Parámetros
        ----------
        directorio_salida : str
            Carpeta donde se guardarán las imágenes procesadas.
        """
        os.makedirs(directorio_salida, exist_ok=True)
        guardadas = 0
        omitidas  = 0

        for ruta, ds in zip(self.rutas, self.datasets):
            nombre_base = os.path.splitext(os.path.basename(ruta))[0]

            # Intentar obtener identificador de estudio para el nombre del archivo
            uid = getattr(ds, "StudyInstanceUID", nombre_base)
            uid_corto = str(uid)[-12:]  # últimos 12 caracteres para no exceder el path

            try:
                arr = ds.pixel_array

                # — 1. Normalización a uint8 —
                arr_f = arr.astype(np.float64)
                min_v, max_v = arr_f.min(), arr_f.max()
                if max_v > min_v:
                    arr_norm = ((arr_f - min_v) / (max_v - min_v) * 255).astype(np.uint8)
                else:
                    arr_norm = np.zeros_like(arr, dtype=np.uint8)

                # Asegurar imagen 2D (algunas DICOM son RGB)
                if arr_norm.ndim == 3:
                    arr_norm = cv2.cvtColor(arr_norm, cv2.COLOR_RGB2GRAY)

                # — 2. Ecualización del histograma —
                arr_ecualizado = cv2.equalizeHist(arr_norm)

                # — 3. Detección de bordes Canny —
                arr_bordes = cv2.Canny(arr_ecualizado, self.CANNY_T1, self.CANNY_T2)

                # — 4. Guardado —
                ruta_eq = os.path.join(directorio_salida, f"{uid_corto}_ecualizada.png")
                ruta_bd = os.path.join(directorio_salida, f"{uid_corto}_bordes.png")
                cv2.imwrite(ruta_eq, arr_ecualizado)
                cv2.imwrite(ruta_bd, arr_bordes)
                guardadas += 1

            except Exception:
                # Dataset sin pixel_array (SR, PR, etc.) → se omite silenciosamente
                omitidas += 1

        print(f"\n   Imágenes guardadas en '{directorio_salida}': {guardadas}")
        print(f"   Datasets sin píxeles omitidos: {omitidas}")

    # ── Utilidades ─────────────────────────────────────────────────────

    def mostrar_dataframe(self):
        """Imprime el DataFrame completo en consola."""
        if self.df.empty:
            print("  El DataFrame está vacío.")
        else:
            print("\n" + self.df.to_string(index=False))

    def exportar_csv(self, ruta_csv="metadatos_dicom.csv"):
        """Exporta el DataFrame a un archivo CSV."""
        if self.df.empty:
            print("   No hay datos para exportar.")
            return
        self.df.to_csv(ruta_csv, index=False, encoding="utf-8-sig")
        print(f"   Metadatos exportados a: {ruta_csv}")

    def resumen(self):
        """Muestra un resumen estadístico del DataFrame."""
        if self.df.empty:
            print("  El DataFrame está vacío.")
            return
        print("\n  INFO:")
        self.df.info()
        print("\n  DESCRIBE (columnas numéricas):")
        print(self.df.describe().to_string())

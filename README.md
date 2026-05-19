# Procesador DICOM — Informática Médica

**Universidad de Antioquia · Facultad de Ingeniería · Bioingeniería · Informática II**

| Integrante |
|---|---|
| Lizeth Giraldo Zuluaga | 
| Nickolas Haches Riascos | 

---

## Estructura del repositorio

```
├── procesador_dicom.py      # Clase ProcesadorDICOM (lógica principal)
├── main_dicom.py            # Menú interactivo de consola
├── requirements.txt         # Dependencias del proyecto
├── .gitignore
└── README.md
```

---

## 1. Descripción del proyecto

Este proyecto implementa una aplicación de consola en Python orientada a objetos para el procesamiento de archivos DICOM, el formato estándar de almacenamiento de imágenes en medicina.

La clase `ProcesadorDICOM` encapsula cuatro etapas principales:

1. **Carga** — escaneo recursivo de un directorio con `pydicom.dcmread()`, con manejo de errores para archivos no DICOM.
2. **Extracción de metadatos** — lectura de ocho tags clínicos (ID y nombre del paciente, estudio, fecha, modalidad, dimensiones) en un DataFrame de Pandas. Los tags ausentes por anonimización quedan como `NaN`.
3. **Análisis de intensidad** — cálculo con NumPy del valor promedio de píxeles de cada imagen, agregado como columna `IntensidadPromedio`.
4. **Procesamiento OpenCV** — normalización a `uint8`, ecualización de histograma y detección de bordes Canny; los resultados se guardan como archivos `.png`.

### Cómo ejecutar

```bash
# 1. Clonar el repositorio
git clone <url-del-repo>
cd <nombre-del-repo>

# 2. Crear y activar el entorno virtual
python -m venv venv
source venv/bin/activate        # Linux / macOS
venv\Scripts\activate           # Windows

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Ejecutar
python main_dicom.py
```

Para obtener archivos DICOM de prueba puede usar los incluidos en el repositorio de `pydicom`:
```
https://github.com/pydicom/pydicom/tree/main/pydicom/data/test_files
```

---

## 2. DICOM y HL7: interoperabilidad en salud

**DICOM** (*Digital Imaging and Communications in Medicine*) es el estándar internacional para la adquisición, almacenamiento, transmisión y visualización de imágenes médicas. Cada archivo DICOM encapsula en un único objeto tanto los píxeles de la imagen como un conjunto de metadatos clínicos (paciente, estudio, modalidad, equipo) codificados en tags con identificadores numéricos estandarizados. Su alcance es principalmente imagenológico: radiografías, tomografías, resonancias, ecografías, entre otras.

**HL7** (*Health Level Seven*), en sus versiones v2, v3 y FHIR, es un estándar de mensajería para el intercambio de información clínica y administrativa entre sistemas de información hospitalaria (HIS, LIS, RIS, etc.). Su dominio son los flujos de trabajo clínicos: órdenes médicas, resultados de laboratorio, admisiones, diagnósticos, prescripciones.

| Dimensión | DICOM | HL7 / FHIR |
|---|---|---|
| **Propósito central** | Imágenes médicas y sus metadatos | Mensajes y recursos clínicos |
| **Formato** | Binario con cabecera de tags | Texto (XML, JSON) o binario v2 |
| **Unidad de intercambio** | Archivo imagen (SOP Instance) | Mensaje / Recurso FHIR |
| **Casos de uso típicos** | PACS, modalidades de imagen | HIS, LIS, historias clínicas |

Ambos estándares son complementarios: en un flujo real, HL7/FHIR gestiona la orden de un estudio imagenológico y HL7 recibe el informe del radiólogo, mientras DICOM transporta las imágenes entre la modalidad, el PACS y las estaciones de diagnóstico. Sin ellos, cada fabricante usaría formatos propietarios, imposibilitando que un equipo de TC de un fabricante y el visualizador de otro hospital se entendieran.

---

## 3. Ecualización de histograma y Canny en imágenes médicas

### Ecualización de histograma (`cv2.equalizeHist`)

La ecualización redistribuye los niveles de gris de forma que el histograma de la imagen resultante sea aproximadamente uniforme, maximizando el contraste global.

**Ventajas en imágenes médicas:**
- Mejora la visibilidad de estructuras en imágenes con bajo contraste inherente (radiografías de tórax en partes blandas, ecografías).
- Es un paso de preprocesamiento rápido y sin parámetros, útil como normalización antes de algoritmos de segmentación o detección.
- Facilita la visualización en pantallas de rango dinámico limitado.

**Limitaciones:**
- Al redistribuir el histograma de forma global, puede **amplificar ruido** en regiones homogéneas (p. ej. fondo de una radiografía).
- En tomografías con unidades Hounsfield bien definidas, la ecualización rompe la relación cuantitativa entre intensidad y densidad tisular, lo que la hace **inapropiada para mediciones densitométricas**.
- No es selectiva: mejora el contraste de artefactos tanto como el de estructuras anatómicas de interés.

**Escenarios clínicos:**
- *Útil*: preprocesamiento previo a la detección automática de nódulos en radiografías de tórax, mejora visual en imágenes de baja calidad técnica.
- *Perjudicial*: análisis cuantitativo de densidad ósea, medición de volúmenes en RM, cualquier tarea donde el valor absoluto del píxel tenga significado diagnóstico.

### Detección de bordes Canny (`cv2.Canny`)

Canny aplica un gradiente gaussiano para suavizar, calcula magnitud y dirección del gradiente, aplica supresión de no-máximos y finalmente usa umbralización por histéresis con dos umbrales (T1, T2).

En este proyecto se usaron **T1 = 50** y **T2 = 150** (relación 1:3 recomendada por el propio Canny):
- T1 = 50 preserva bordes suaves como los de tejidos blandos y órganos de densidad intermedia.
- T2 = 150 confirma únicamente los bordes de alto gradiente, como los contornos óseos o calcificaciones.

**Ventajas:**
- Delinea con precisión los contornos de estructuras anatómicas, útil como insumo para algoritmos de segmentación semiautomática.
- Permite detectar fracturas, bordes de tumores o contornos cardíacos en preprocesamiento.

**Limitaciones:**
- Muy sensible al ruido y a los parámetros: umbrales incorrectos generan bordes falsos o pierden estructuras relevantes.
- No distingue bordes patológicos de bordes fisiológicos sin contexto semántico.
- En imágenes de RM con múltiples tejidos de gradiente similar, puede perder límites tisulares importantes.

**Escenarios:**
- *Útil*: detección de contornos óseos en radiografías, preprocesamiento para segmentación de órganos, control de calidad de imagen.
- *Perjudicial*: imágenes con artefactos de movimiento, imágenes de muy bajo contraste (ecografías) donde los gradientes de ruido dominan.

---

## 4. Dificultades encontradas e importancia de las herramientas Python

### Dificultades encontradas

- **Anonimización de datos**: muchos archivos DICOM de fuentes públicas tienen tags eliminados o modificados por privacidad. Fue necesario manejar ausencia de tags con `getattr(ds, keyword, None)` y registrar `NaN` en el DataFrame en lugar de lanzar excepciones.
- **Diversidad de modalidades**: no todos los archivos DICOM contienen píxeles (modalidades SR —Structured Report—, PR —Presentation State—, KO —Key Object—). El bloque `try/except` en `calcular_intensidad()` y `procesar_imagenes()` fue esencial para no interrumpir el flujo.
- **Profundidad de bits**: las imágenes DICOM pueden ser de 12 o 16 bits, incompatibles directamente con `cv2.equalizeHist()` que requiere `uint8`. La normalización min-max a `[0, 255]` resolvió este problema sin perder información relativa de contraste.
- **Imágenes RGB en DICOM**: algunas modalidades (fotografía dermatológica, endoscopia) generan DICOM con `pixel_array` tridimensional. La conversión a escala de grises con `cv2.cvtColor` fue necesaria antes de la ecualización.

### Importancia de las herramientas Python para el análisis de datos médicos

El ecosistema Python representa hoy el estándar de facto en informática médica por varias razones:

- **`pydicom`** abstrae completamente la complejidad del estándar DICOM (más de 4 000 tags, múltiples transfer syntaxes, compresión JPEG/RLE) en una interfaz Pythonica simple.
- **`numpy`** permite operar sobre arreglos de píxeles de alta dimensión con rendimiento cercano al de C, indispensable para imágenes de 512×512 o mayores.
- **`pandas`** facilita el manejo tabular de metadatos heterogéneos (strings, fechas, enteros) con soporte nativo para valores faltantes (`NaN`), que son frecuentes en datos clínicos reales.
- **`opencv-python`** pone a disposición en Python algoritmos de visión computacional maduros (ecualización, Canny, transformaciones morfológicas) que de otro modo requerirían implementación manual.

Juntas, estas bibliotecas permiten prototipar en horas flujos de análisis que en lenguajes de bajo nivel tomarían semanas, acelerando la investigación biomédica y el desarrollo de herramientas de apoyo diagnóstico.

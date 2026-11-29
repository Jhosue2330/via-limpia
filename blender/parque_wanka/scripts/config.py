"""Configuración exacta y constantes maestras para Mi Parque Wanka (Huancayo, Perú)."""
import math
import os

ROOT_DIR = "/home/alejandro/.gemini/antigravity/scratch/parque_wanka"
SCRIPTS_DIR = os.path.join(ROOT_DIR, "scripts")
REFS_DIR = os.path.join(ROOT_DIR, "references")
RENDERS_DIR = os.path.join(ROOT_DIR, "renders")
BLEND_PATH = os.path.join(ROOT_DIR, "parque_wanka.blend")
LAYOUT_JSON = os.path.join(ROOT_DIR, "layout.json")
LIGHTING_JSON = os.path.join(ROOT_DIR, "iluminacion.json")
QA_JSON = os.path.join(ROOT_DIR, "qa_report.json")
PROGRESO_MD = os.path.join(ROOT_DIR, "PROGRESO.md")
README_MD = os.path.join(ROOT_DIR, "README.md")

CATEDRAL_BLEND = "/home/alejandro/.gemini/antigravity/scratch/catedral_huancayo/catedral_huancayo.blend"
CATEDRAL_COLLECTION = "01_Estructura"
CATEDRAL_POS = (0.0, 98.0, 0.0)

# Colecciones EXACTAS exigidas en el archivo maestro
COLLECTIONS = [
    "00_Referencias",
    "01_Suelo_y_Plaza",
    "02_Mobiliario",
    "03_Letras_Huancayo",
    "04_Vegetacion",
    "05_Biblioteca_Arboles",
    "06_Calles",
    "07_Casas_Ladrillo",
    "08_Casas_Andinas",
    "09_Edificios",
    "10_Vehiculos",
    "11_Catedral_Enlazada",
    "12_Fondo_Montanas_Cielo",
    "13_Iluminacion",
    "14_Camaras_Render",
    "99_Biblioteca_Variantes",
]

# Materiales especiales con nombre FIJO
MAT_VIDRIO_VENTANA = "Mat_Vidrio_Ventana"
MAT_FOCO = "Mat_Foco"
MAT_AGUA = "Mat_Agua"
MAT_LETRAS_LUZ = "Mat_Letras_Luz"

SPECIAL_MATERIALS = [
    MAT_VIDRIO_VENTANA,
    MAT_FOCO,
    MAT_AGUA,
    MAT_LETRAS_LUZ,
]

# Distribución exacta del parque y la ciudad (en metros y grados horarios desde +Y)
PLAZA_RADIUS = 9.0
FOUNTAIN_RADIUS = 4.6
FOUNTAIN_BASIN_H = 0.72
FOUNTAIN_TOTAL_H = 2.90

STRAIGHT_PATH_ANGLES = [0.0, 90.0, 180.0, 270.0]
STRAIGHT_PATH_WIDTH = 2.6
STRAIGHT_PATH_R_START = 4.5
STRAIGHT_PATH_R_END = 38.5

RING_PATH_RADIUS = 16.9
RING_PATH_WIDTH = 1.4

PLOT_RADIUS = 13.5
PLOT_ANGLES = [15.0 + 30.0 * i for i in range(12)]
PLOT_SOIL_DIAMETER = 3.0
PLOT_BORDER_RADIUS = 1.6
PLOT_BORDER_WIDTH = 0.22
PLOT_BORDER_HEIGHT = 0.12

BENCH_RADIUS = 6.5
BENCH_ANGLES = [45.0, 135.0, 225.0, 315.0]

PARK_LAMP_RADIUS = 18.7
PARK_LAMP_ANGLES = [22.5 + 45.0 * i for i in range(8)]
PARK_LAMP_BULB_Z = 4.6

LAWN_R_END = 24.0
MEADOW_R_END = 38.5

LETTERS_RADIUS = 32.0
LETTERS_ANGLE_START = 25.0
LETTERS_ANGLE_END = 65.0
LETTERS_ANGLE_CENTER = 45.0
LETTERS_HEIGHT = 2.2
LETTERS_THICKNESS = 0.5

# Calles
SIDEWALK_INNER_R0 = 38.5
SIDEWALK_INNER_R1 = 40.0
AVENUE_R0 = 40.0
AVENUE_R1 = 47.0
AVENUE_CENTERLINE_R = 43.5
SIDEWALK_OUTER_R0 = 47.0
SIDEWALK_OUTER_R1 = 49.0

RADIAL_AVE_WIDTH = 9.8
RADIAL_AVE_R0 = 49.0
RADIAL_AVE_R1 = 135.0
RADIAL_SIDEWALK_W = 2.2

AVE_LAMP_RADIUS = 48.2
AVE_LAMP_ANGLES = [7.5 + 15.0 * i for i in range(24)]

# Anillos de la ciudad
RING1_R = 52.0   # Casas de ladrillo (2-3 pisos) + algunas andinas
RING2_R = 70.0   # Casas andinas coloniales (3-4 pisos)
RING3_R = 98.0   # Edificios modernos (4-8 pisos), dejando ±22° libres alrededor de 0°
CATEDRAL_GAP_HALF_DEG = 22.0

# Fondo
HILLS_R = 175.0
MOUNTAINS_R = 280.0

# 8 especies nativas y alturas adultas objetivo (etapa 4)
TREE_SPECIES = {
    "cantuta":    {"label": "Cantuta",       "h4": 1.7, "stages": [0.18, 0.42, 0.85, 1.30, 1.70]},
    "molle":      {"label": "Molle",         "h4": 5.5, "stages": [0.22, 0.58, 1.65, 3.60, 5.50]},
    "aliso":      {"label": "Aliso",         "h4": 8.0, "stages": [0.22, 0.65, 2.20, 5.20, 8.00]},
    "quishuar":   {"label": "Quishuar",      "h4": 5.0, "stages": [0.20, 0.55, 1.55, 3.30, 5.00]},
    "chachacomo": {"label": "Chachacomo",    "h4": 4.7, "stages": [0.20, 0.52, 1.45, 3.15, 4.70]},
    "tara":       {"label": "Tara",          "h4": 4.5, "stages": [0.20, 0.50, 1.40, 3.00, 4.50]},
    "quenua":     {"label": "Queñua",        "h4": 4.3, "stages": [0.20, 0.48, 1.35, 2.85, 4.30]},
    "puya":       {"label": "Puya Raimondii","h4": 8.0, "stages": [0.22, 0.65, 1.50, 2.75, 8.00]},
}

# Presupuestos máximos de triángulos (evaluados con modificadores)
BUDGETS = {
    "park_floor": 40000,
    "pileta": 12000,
    "letras_huancayo": 10000,
    "banca": 1500,
    "farol_parque": 2000,
    "farola_avenida": 1500,
    "tachos_reciclaje": 1500,
    "arco_entrada": 5000,
    "parcela": 600,
    "vegetacion_item": 1500,
    "calles_y_suelo": 60000,
    "casa_ladrillo": 8000,
    "casa_andina": 10000,
    "edificio": 12000,
    "vehiculo": 3000,
    "arbol_etapa_0": 1000,
    "arbol_etapa_1": 1000,
    "arbol_etapa_2": 4000,
    "arbol_etapa_3": 8000,
    "arbol_etapa_4": 12000,
    "fondo_montanas_nubes": 50000,
}

def polar_to_xy(radius: float, angle_deg: float):
    """Convierte radio y ángulo horario desde +Y hacia +X en (x, y)."""
    rad = math.radians(angle_deg)
    return (radius * math.sin(rad), radius * math.cos(rad))

def facing_center_rot_z(angle_deg: float) -> float:
    """Rotación Euler Z (en radianes) para que un objeto orientado hacia -Y mire al origen (0,0)."""
    return -math.radians(angle_deg)

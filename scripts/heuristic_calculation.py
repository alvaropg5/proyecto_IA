import json
import math
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


def calculate_time(lat1: float, lon1: float, lat2: float, lon2: float, network_a: str, network_b: str) -> float:
    earth_radius = 6371  # Radio de la Tierra en kilómetros

    max_speed = 80  # Velocidad máxima por defecto en km/h para el Metro
    if network_a.startswith("Ecovía") and network_b.startswith("Ecovía"):
        max_speed = 50  # Velocidad máxima en km/h para la Ecovía

    # Calcular la distancia usando la fórmula de Haversine
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    a = (
        math.sin(delta_phi / 2) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(delta_lambda / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    distance = earth_radius * c

    travel_time = round((distance / max_speed) * 60, 2)  # Convertir a minutos
    return travel_time


def generate_heuristics_json() -> None:
    with open(DATA_DIR / "stops.json", "r", encoding="utf-8") as file:
        data = json.load(file)

    nodes = data["elements"]
    heuristic_matrix = {}

    for node_a in nodes:
        id_a = node_a["tags"]["name"]
        lat_a = node_a["lat"]
        lon_a = node_a["lon"]
        # Cada estación guarda un diccionario con la heurística hacia todas las demás estaciones
        heuristic_matrix[id_a] = {}

        for node_b in nodes:
            id_b = node_b["tags"]["name"]
            lat_b = node_b["lat"]
            lon_b = node_b["lon"]

            if id_a == id_b:
                heuristic_matrix[id_a][id_b] = 0
            else:
                travel_time = calculate_time(
                    lat_a,
                    lon_a,
                    lat_b,
                    lon_b,
                    node_a["tags"]["network"],
                    node_b["tags"]["network"],
                )
                heuristic_matrix[id_a][id_b] = travel_time

    # Guardar la matriz de heurísticas en un archivo JSON
    with open(DATA_DIR / "heuristics.json", "w", encoding="utf-8") as file:
        json.dump(heuristic_matrix, file, indent=2, ensure_ascii=False)


if __name__ == "__main__":
    generate_heuristics_json()
import json
from pathlib import Path
import re
import networkx as nx


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

# Cargar las aristas del grafo y los datos heurísticos desde los archivos JSON
with open(DATA_DIR / "time_graph.json", "r", encoding="utf-8") as file:
    time_graph = json.load(file)

with open(DATA_DIR / "heuristics.json", "r", encoding="utf-8") as file:
    heuristics = json.load(file)

graph = nx.Graph()

# Rellenar el grafo con las aristas y los tiempos de viaje
for origin, neighbors in time_graph.items():
    for destination, info in neighbors.items():
        graph.add_edge(origin, destination, weight=info["tiempo"], line=info["linea"])


# Devolver el valor heurístico entre dos nodos
def get_heuristic(node1: str, node2: str) -> float:
    return heuristics[node1][node2]


def astar_algorithm(start: str, goal: str) -> tuple[list[str], float]:
    route = nx.astar_path(graph, start, goal, heuristic=get_heuristic, weight="weight")
    # Eliminar los sufijos de línea de los nombres de las estaciones para una salida más limpia
    route = [re.sub(r"L1|L2|L3|Ecovía", "", station).strip() for station in route]
    route = list(dict.fromkeys(route))  # Eliminar duplicados manteniendo el orden

    total_time = nx.astar_path_length(graph, start, goal, heuristic=get_heuristic, weight="weight")
    # Ajustar el tiempo total asumiendo que cada estación intermedia añade 0.5 minutos
    real_time = total_time + 0.5 * (len(route) - 2)

    return route, real_time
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

# Obtiene todas las sub-paradas que coinciden con el nombre de la estación proporcionado, eliminando los pre/sufijos de línea
def get_matching_nodes(station_name: str) -> list[str]:
    if station_name in graph:
        return [station_name]
    return [
        node for node in graph.nodes
        if re.sub(r"L1|L2|L3|Ecovía", "", node).strip() == station_name
    ]

def astar_algorithm(start: str, goal: str) -> tuple[list[str], float]:
    #Se buscan todas las sub-paradas que coinciden con los nombres de las estaciones de inicio y destino
    start_nodes = get_matching_nodes(start)
    goal_nodes = get_matching_nodes(goal)

    best_route = None
    best_time = float("inf") #Comienza como +infinito para asegurar que cualquier ruta encontrada sea mejor

    #Se ejecuta A* para cada combinación de sub-paradas de inicio y destino, buscando la ruta más rápida(para no tomar un transbordo innecesario)
    for start_node in start_nodes:
        for goal_node in goal_nodes:
                raw_route = nx.astar_path(graph, start_node, goal_node, heuristic=get_heuristic, weight="weight")
                total_time = nx.astar_path_length(graph, start_node, goal_node, heuristic=get_heuristic, weight="weight")

                if total_time < best_time:
                    best_time = total_time
                    best_route = raw_route

    # Eliminar los pre/sufijos de línea de los nombres de las estaciones para que la salida coincida con las estaciones en la interfaz
    route = [re.sub(r"L1|L2|L3|Ecovía", "", station).strip() for station in best_route]
    route = list(dict.fromkeys(route))  # Eliminar duplicados manteniendo el orden
    # Ajustar el tiempo total asumiendo que cada estación intermedia añade 0.5 minutos
    real_time = best_time + 0.5 * (len(route) - 2)

    return route, real_time
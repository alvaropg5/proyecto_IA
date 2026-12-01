import json
import networkx as nx
import re


 #Se crea el grafo a partir de los datos de los archivos JSON
with open("data/time_graph.json", "r", encoding="utf-8") as file:
    time_graph = json.load(file)

with open("data/heuristics.json", "r", encoding="utf-8") as file:
    heuristic = json.load(file)

graph = nx.Graph()

for origin, neighbors in time_graph.items():
    for destination, info in neighbors.items():
        graph.add_edge(origin, destination, weight=info['tiempo'], linea=info['linea'])

def get_heuristic(node1, node2)-> tuple[list[str], float]:
    return heuristic[node1][node2]

def astar_algorithm(start, goal):
    route = nx.astar_path(graph, start, goal, heuristic=get_heuristic, weight='weight')
    #Se eliminan las terminaciones de las estaciones que indican la línea a la que pertenecen, para que se vea más limpio el resultado
    route = [re.sub(r"L1|L2|L3|Ecovía", "", station).strip() for station in route] 
    route = list(dict.fromkeys(route))  # Eliminar duplicados mientras se mantiene el orden
    total_time = nx.astar_path_length(graph, start, goal, heuristic=get_heuristic, weight='weight')
    # Adjustment of the actual time, taking into account that each station adds 0.5 minutes to the total time
    real_time = total_time+  0.5 * (len(route) - 2)

    return route, real_time
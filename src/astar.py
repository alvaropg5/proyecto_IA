import json
from pathlib import Path
import re
import networkx as nx


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

# Load graph edges and heuristic data from JSON files
with open(DATA_DIR / "time_graph.json", "r", encoding="utf-8") as file:
    time_graph = json.load(file)

with open(DATA_DIR / "heuristics.json", "r", encoding="utf-8") as file:
    heuristics = json.load(file)

graph = nx.Graph()

# Fill the graph with edges and travel times
for origin, neighbors in time_graph.items():
    for destination, info in neighbors.items():
        graph.add_edge(origin, destination, weight=info["tiempo"], line=info["linea"])


# Return the heuristic value between two nodes
def get_heuristic(node1: str, node2: str) -> float:
    return heuristics[node1][node2]


def astar_algorithm(start: str, goal: str) -> tuple[list[str], float]:
    route = nx.astar_path(graph, start, goal, heuristic=get_heuristic, weight="weight")
    # Strip line suffixes from station names for a cleaner output
    route = [re.sub(r"L1|L2|L3|Ecovía", "", station).strip() for station in route]
    route = list(dict.fromkeys(route))  # Remove duplicates while preserving order

    total_time = nx.astar_path_length(graph, start, goal, heuristic=get_heuristic, weight="weight")
    # Adjust total time assuming each intermediate station adds 0.5 minutes
    real_time = total_time + 0.5 * (len(route) - 2)

    return route, real_time
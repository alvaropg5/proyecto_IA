import csv
import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"


def generate_csv() -> None:
    with open(DATA_DIR / "stops_no_transfers.json", "r", encoding="utf-8") as file:
        stops_data = json.load(file)

    with open(DATA_DIR / "time_graph_no_transfers.json", "r", encoding="utf-8") as file:
        graph = json.load(file)

    # Generar el CSV de nodos y mapear cada nombre de estación a su ID para el CSV de aristas
    name_to_id = {}
    with open(DATA_DIR / "stops.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow(["id", "name", "lat", "lon", "network"])
        for station_id, node in enumerate(stops_data["elements"]):
            name = node["tags"]["name"]
            name_to_id[name] = station_id
            writer.writerow([
                station_id,
                name,
                node["lat"],
                node["lon"],
                node["tags"]["network"],
            ])

    # Generar el CSV de aristas
    seen_edges = set()
    with open(DATA_DIR / "edges.csv", "w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([
            "origin",
            "destination",
            "origin_name",
            "destination_name",
            "line",
            "time_minutes",
        ])

        for origin, neighbors in graph.items():
            for destination, info in neighbors.items():
                # Evitar duplicar la misma arista en sentido inverso (A->B y B->A)
                edge_pair = tuple(sorted((origin, destination)))
                if edge_pair in seen_edges:
                    continue
                seen_edges.add(edge_pair)

                writer.writerow([
                    name_to_id[origin],
                    name_to_id[destination],
                    origin,
                    destination,
                    info["linea"],
                    info["tiempo"],
                ])


if __name__ == "__main__":
    generate_csv()
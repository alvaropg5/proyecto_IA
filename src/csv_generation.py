import json, csv

def generar_csv():
    with open('paradas_sin_transbordos.json', 'r', encoding='utf-8') as file:
        paradas_data = json.load(file)

    with open('grafo_tiempos_sin_transbordos.json', 'r', encoding='utf-8') as file:
        grafo = json.load(file)

    #Generar csv de nodos y se guarda el id de cada nodo en un diccionario para usarlo al generar el csv de aristas
    nombre_a_id = {}
    with open('data/paradas.csv', 'w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(['id','nombre', 'lat', 'lon', 'red'])
        for id_estacion, nodo in enumerate(paradas_data['elements']):
            nombre = nodo['tags']['name']
            nombre_a_id[nombre] = id_estacion
            writer.writerow([
                id_estacion,
                nombre,
                nodo['lat'],
                nodo['lon'],
                nodo['tags']['network']
            ])

    #Generación csv aristas:


    aristas_vistas = set()
    with open('data/aristas.csv', 'w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(['origen','destino','origen_nombre','destino_nombre','linea','tiempo_minutos'])

        for origen, vecinos in grafo.items():
            for destino, info in vecinos.items():
                # Evita duplicar la misma arista en sentido inverso (A->B y B->A)
                par = tuple(sorted((origen, destino)))
                if par in aristas_vistas:
                    continue
                aristas_vistas.add(par)

                writer.writerow([
                    nombre_a_id[origen],
                    nombre_a_id[destino],
                    origen,
                    destino,
                    info["linea"],
                    info["tiempo"],
                ])



generar_csv()
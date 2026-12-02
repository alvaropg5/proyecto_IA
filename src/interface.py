from pathlib import Path
from nicegui import ui
import pandas as pd

from astar import astar_algorithm
from database import login, register_user, update_favorites, update_user


# Rutas automáticas relativas a la raíz del proyecto
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
LOGO_PATH = BASE_DIR / "assets" / "logo_app.png"

# Cargar los archivos CSV de nodos y aristas
df_nodes = pd.read_csv(DATA_DIR / "stops.csv")
df_edges = pd.read_csv(DATA_DIR / "edges.csv")

# Mapear nombres de estaciones a sus coordenadas (latitud, longitud)
coordinates = {
    row["name"]: (row["lat"], row["lon"])
    for _, row in df_nodes.iterrows()
}
#Diccionario que indica si una estación es de transbordo (True) o no (False)
is_transfer_dict = {
    row["name"]: "/" in str(row["network"])
    for _, row in df_nodes.iterrows()
}

# Mapear nombres de estaciones a su red de transporte (ej., Línea 1, Ecovía)
station_network = {
    row["name"]: str(row["network"])
    for _, row in df_nodes.iterrows()
}
#Diccionario que relaciona cada par de estaciones con la línea de transporte que las conecta
segment_line = {}
for _, row in df_edges.iterrows():
    u, v, line = row["origin_name"], row["destination_name"], row["line"]
    segment_line[(u, v)] = line
    segment_line[(v, u)] = line

# Colores de las líneas de transporte
line_colors = {
    "Línea 1": "#facc15",  # Amarillo
    "Línea 2": "#1FB840",  # Verde
    "Línea 3": "#dc2626",  # Rojo
    "Ecovía": "#9023b7",   # Morado
}
#Lista para almacenar las capas del mapa que representan la ruta óptima trazada
route_layers = []
# Variables globales para el manejo de la sesión del usuario y la edición de favoritos
current_user = None
editing_fav_field = None
favorites_open = False
selected_station = None

FAVORITES_CONFIG = [
    ("fav_house", "Casa", "house"),
    ("fav_work", "Trabajo", "work"),
    ("fav_1", "Favorita 1", "star"),
    ("fav_2", "Favorita 2", "star"),
]

#Función para actualizar el panel de la línea de tiempo con la ruta y el tiempo de viaje calculado
def update_timeline_drawer(route: list[str], travel_time: float) -> None:
    timeline_container.clear()
    with timeline_container:
        # Encabezado con el tiempo total del trayecto
        with ui.row().classes("items-center gap-2 mb-3"):
            ui.icon("directions_subway", color="#f59e0b").classes("text-2xl")
            ui.label(f"Tiempo total: {travel_time} minutos").classes(
                "text-xl font-bold text-amber-500"
            )

        # Tarjeta interna con desplazamiento para las paradas de la ruta
        with ui.scroll_area().classes("w-full flex-grow rounded-xl p-4").style(
            "background-color: #0f172a;"
        ):
            with ui.column().classes("w-full gap-0"):
                previous_line = None
                for i, station in enumerate(route):
                    # Determinar el color de la línea para el tramo actual
                    if i < len(route) - 1:
                        current_line = segment_line.get((station, route[i + 1]), "Línea 1")
                    else:
                        current_line = previous_line or "Línea 1"
                    current_color = line_colors.get(current_line, "#3b82f6")

                    # Mostrar indicador de transbordo si cambia la línea
                    if previous_line is not None and current_line != previous_line:
                        with ui.row().classes("items-stretch no-wrap gap-3"):
                            with ui.column().classes("items-center w-6"):
                                ui.element("div").classes(
                                    "w-0.5 h-8 border-l-2 border-dashed border-slate-400"
                                )
                            with ui.column().classes("justify-center pb-2"):
                                ui.label(f"Transbordo a {current_line}").classes(
                                    "text-xs italic text-slate-400"
                                )

                    # Fila de estación (punto, línea vertical conectora y nombre de la estación)
                    with ui.row().classes("items-stretch no-wrap gap-x-3 gap-y-0"):
                        with ui.column().classes("items-center w-6 gap-0"):
                            ui.element("div").classes(
                                "w-4 h-4 rounded-full border-2 border-white shrink-0"
                            ).style(f"background-color: {current_color};")
                            if i < len(route) - 1:
                                ui.element("div").classes(
                                    "w-1 flex-grow min-h-[28px] -mt-0.5 -mb-0.5"
                                ).style(f"background-color: {current_color};")

                        with ui.column().classes("pb-4 gap-0"):
                            ui.label(station).classes(
                                "text-sm font-bold text-amber-400 leading-tight"
                            )
                            if i == 0:
                                ui.label("Origen").classes("text-xs text-slate-400")
                            elif i == len(route) - 1:
                                ui.label("Destino").classes("text-xs text-slate-400")

                    previous_line = current_line


def open_favorite_editor(field: str, label: str, current_value: str | None) -> None:
    global editing_fav_field
    editing_fav_field = field
    lbl_fav_title.set_text(f"Configurar parada: {label}")
    select_fav_station.set_value(current_value)
    dialog_favorite.open()


def save_favorite() -> None:
    global current_user
    if not current_user or not editing_fav_field:
        return
    station = select_fav_station.value
    updated_user = update_favorites(current_user.id, editing_fav_field, station)
    if updated_user:
        current_user = updated_user
        user_panel.refresh()
        ui.notify("Parada favorita guardada", type="positive")
    dialog_favorite.close()

#Definimos este campo como refreshable para que se actualice automáticamente cuando el usuario inicie sesión, cierre sesión o edite sus favoritos
@ui.refreshable
def user_panel() -> None: #Genera el panel de usuario en la interfaz, mostrando el estado de la sesión y las paradas favoritas
    global favorites_open
    with ui.column().classes("w-full gap-2"):
        # Barra superior de sesión/cuenta
        with ui.row().classes(
            "w-full items-center justify-between bg-slate-900 p-2 rounded-lg border-slate-700"
        ):
            if current_user is None:
                ui.label("Modo: Invitado").classes("text-xs text-slate-300")
                ui.button(
                    "Iniciar sesión",
                    icon="login",
                    on_click=lambda: dialog_login.open(),
                ).props("dense flat").classes("text-amber-400 text-xs")
            else:
                ui.label(f"Bienvenido, {current_user.name}").classes(
                    "text-xs font-bold text-white truncate"
                )
                ui.button(
                    "Cuenta",
                    icon="manage_accounts",
                    on_click=open_account,
                ).props("dense flat").classes("text-amber-400 text-xs")

        # Lista de 4 paradas favoritas
        if current_user is not None:
            with ui.expansion(
                "Mis paradas favoritas",
                icon="star",
                value=favorites_open,
                on_value_change=lambda e: globals().update(favorites_open=e.value),
            ).props(
                'dense header-class="text-xs font-semibold text-amber-400 px-3 py-2"'
            ).classes("w-full bg-slate-900 rounded-lg border border-slate-700 text-white"):
                #Sección de favoritos expandible, mostrando cada parada favorita y permitiendo su edición
                with ui.column().classes("w-full p-2 pt-0 gap-1.5"):
                    for field, label, icon in FAVORITES_CONFIG:
                        saved_station = getattr(current_user, field, None)
                        with ui.row().classes(
                            "w-full items-center justify-between no-wrap bg-slate-800/80 px-2 py-1 rounded"
                        ):
                            click_action = (
                                (lambda st=saved_station: open_station_dialog(st))
                                if saved_station
                                else (lambda f=field, lb=label: open_favorite_editor(f, lb, None))
                            )
                            with ui.row().on("click", click_action).classes(
                                "items-center gap-2 flex-grow min-w-0 cursor-pointer"
                            ):
                                ui.icon(icon, color="#f59e0b").classes("text-base shrink-0")
                                with ui.column().classes("gap-0 min-w-0"):
                                    ui.label(label).classes(
                                        "text-[11px] text-slate-400 leading-none"
                                    )
                                    ui.label(saved_station or "Sin asignar").classes(
                                        "text-xs font-medium truncate "
                                        + ("text-white" if saved_station else "text-slate-500 italic")
                                    )

                            ui.button(
                                icon="edit",
                                on_click=lambda f=field, lb=label, st=saved_station: open_favorite_editor(
                                    f, lb, st
                                ),
                            ).props("dense flat round size=xs").classes(
                                "text-slate-400 hover:text-amber-400 shrink-0"
                            )


def handle_login() -> None:
    global current_user
    email = (in_login_email.value or "").strip()
    password = (in_login_password.value or "").strip()
    if not email or not password:
        ui.notify("Por favor, complete todos los campos.", type="warning")
        return

    user = login(email, password)
    if user:
        current_user = user
        user_panel.refresh()
        ui.notify(f"Bienvenido, {user.name}!", type="positive")
        dialog_login.close()
    else:
        ui.notify("Usuario o contraseña incorrectos.", type="negative")


def handle_register() -> None:
    global current_user
    name = (in_reg_name.value or "").strip()
    email = (in_reg_email.value or "").strip()
    password = (in_reg_password.value or "").strip()

    if not name or not email or not password:
        ui.notify("Por favor, complete todos los campos.", type="warning")
        return

    try:
        user = register_user(name, email, password)
        current_user = user
        user_panel.refresh()
        ui.notify(f"Usuario {user.name} registrado exitosamente!", type="positive")
        dialog_login.close()
    except ValueError as e:
        ui.notify(str(e), type="negative")


def continue_as_guest() -> None:
    global current_user
    current_user = None
    user_panel.refresh()
    dialog_login.close()


def open_account() -> None:
    edit_name.set_value(current_user.name)
    edit_email.set_value(current_user.email)
    edit_password.set_value(current_user.password)
    dialog_account.open()


def save_account_changes() -> None:
    global current_user
    name = (edit_name.value or "").strip()
    email = (edit_email.value or "").strip()
    password = (edit_password.value or "").strip()

    if not name or not email or not password:
        ui.notify("Por favor, complete todos los campos.", type="warning")
        return

    try:
        updated_user = update_user(current_user.id, name, email, password)
        if updated_user:
            current_user = updated_user
            user_panel.refresh()
            ui.notify("Cuenta actualizada exitosamente!", type="positive")
            dialog_account.close()
    except ValueError as e:
        ui.notify(str(e), type="negative")


def logout() -> None:
    global current_user
    current_user = None
    user_panel.refresh()
    dialog_account.close()
    ui.notify("Sesión cerrada.", type="info")


def open_station_dialog(station_name: str) -> None:
    global selected_station
    selected_station = station_name
    lbl_popup_name.set_text(selected_station)
    lbl_popup_network.set_text(f"Red: {station_network.get(selected_station, '')}")
    dialog_station.open()


def on_map_click(event) -> None:
    global selected_station
    click_lat = event.args["latlng"]["lat"]
    click_lon = event.args["latlng"]["lng"]

    # Buscar la estación más cercana a las coordenadas del clic
    closest_station = None
    min_distance = float("inf")
    for name, (lat, lon) in coordinates.items():
        distance = (lat - click_lat) ** 2 + (lon - click_lon) ** 2
        if distance < min_distance:
            min_distance = distance
            closest_station = name

    # Umbral de distancia adaptado al zoom para coincidir con el tamaño del marcador
    threshold = (0.0035 * (2 ** (12 - transit_map.zoom))) ** 2
    if closest_station and min_distance <= threshold:
        open_station_dialog(closest_station)


def set_origin() -> None:
    if selected_station:
        select_origin.set_value(selected_station)
        ui.notify(f"Origen: {selected_station}", type="info")
    dialog_station.close()


def set_destination() -> None:
    if selected_station:
        select_destination.set_value(selected_station)
        ui.notify(f"Destino: {selected_station}", type="info")
    dialog_station.close()


def clear_panel() -> None:
    global route_layers
    select_origin.set_value(None)
    select_destination.set_value(None)
    for layer in route_layers:
        transit_map.remove_layer(layer)
    route_layers.clear()
    route_drawer.hide()


def swap_stations() -> None:
    current_origin = select_origin.value
    current_destination = select_destination.value
    select_origin.set_value(current_destination)
    select_destination.set_value(current_origin)


def plot_optimal_route() -> None:
    global route_layers
    origin = select_origin.value
    destination = select_destination.value

    if not origin or not destination:
        ui.notify("Por favor, seleccione un origen y un destino.", type="warning")
        return
    if origin == destination:
        ui.notify("El origen y el destino no pueden ser iguales.", type="warning")
        return

    route, travel_time = astar_algorithm(origin, destination)
    for layer in route_layers:
        transit_map.remove_layer(layer)
    route_layers.clear()

    route_points = [coordinates[station] for station in route]
    blue_line = transit_map.generic_layer(
        name="polyline",
        args=[route_points, {"color": "#2563eb", "weight": 9, "opacity": 0.95}],
    )
    route_layers.append(blue_line)

    for station in route:
        lat, lon = coordinates[station]
        is_transfer = is_transfer_dict.get(station, False)
        marker = transit_map.generic_layer(
            name="circleMarker",
            args=[
                [lat, lon],
                {
                    "radius": 7 if is_transfer else 5,
                    "color": "#1e293b",
                    "weight": 2,
                    "fillColor": "#ffffff" if is_transfer else "#334155",
                    "fillOpacity": 1.0,
                },
            ],
        )
        route_layers.append(marker)

    update_timeline_drawer(route, travel_time)
    route_drawer.show()

#Título de la página y configuración del contenedor principal
ui.page_title("Metrorrey - Ruta Óptima")
ui.query(".nicegui-content").classes("p-0")

#Drawer lateral para mostrar la ruta óptima y el tiempo de viaje
route_drawer = ui.right_drawer(value=False, fixed=True).classes(
    "w-80 p-4 flex flex-col justify-between text-white"
).style("background-color: #1d2a3f;")
with route_drawer:
    timeline_container = ui.column().classes("w-full flex-grow overflow-hidden gap-2")
    ui.button("Cerrar", on_click=route_drawer.hide).classes(
        "w-full mt-3 font-bold text-slate-200"
    ).style("background-color: #451a1a;")

with ui.row().classes("w-full h-screen no-wrap p-0 gap-0 bg-slate-100"):
    with ui.card().classes(
        "w-96 h-full p-6 rounded-none flex flex-col no-wrap justify-between overflow-y-auto gap-4 text-white"
    ).style("background-color: #1d2a3f;"):
        with ui.column().classes("w-full gap-4"):
            ui.image(LOGO_PATH).classes("w-full mb-2 rounded-lg")

            user_panel()

            station_names = sorted(coordinates.keys())
            select_origin = ui.select(
                station_names, label="Origen", with_input=True
            ).props('outlined bg-color="white"').classes("w-full")
            ui.button(icon="swap_vert", on_click=swap_stations).props(
                "round dense flat"
            ).classes("self-center -my-2 text-amber-400 hover:bg-slate-800").tooltip(
                "Invertir origen y destino"
            )
            select_destination = ui.select(
                station_names, label="Destino", with_input=True
            ).props('outlined bg-color="white"').classes("w-full")
            with ui.row().classes("w-full gap-2 no-wrap"):
                ui.button("Buscar", on_click=plot_optimal_route).classes(
                    "flex-1 bg-blue-600 text-white text-xs py-2.5"
                )
                ui.button("Limpiar", on_click=clear_panel).props("outline").classes(
                    "flex-1 text-slate-300 text-xs py-2.5"
                )

        # Leyenda inferior
        with ui.column().classes("gap-1 text-xs text-slate-600"):
            ui.label("● Línea 1 (Talleres - Exposición)").style(
                "color: #facc15; font-weight: bold;"
            )
            ui.label("● Línea 2 (Sendero - Zaragoza)").style(
                "color: #1FB840; font-weight: bold;"
            )
            ui.label("● Línea 3 (Zaragoza - Hosp. Metropolitano)").style(
                "color: #f87171; font-weight: bold;"
            )
            ui.label("● Ecovía (Lincoln - Valle Soleado)").style(
                "color: #9023b7; font-weight: bold;"
            )
            ui.link(
                "Página oficial de Metrorrey",
                "https://www.metrorrey.mx/",
                new_tab=True,
            ).classes("text-sky-400 hover:underline mt-2 font-medium")

    # Panel del mapa de Monterrey
    transit_map = ui.leaflet(center=(25.7100, -100.3100), zoom=12).classes(
        "flex-grow h-full rounded-xl shadow-md"
    )
    transit_map.on("map-click", on_map_click)
    ui.add_head_html("<style>.leaflet-interactive { cursor: pointer !important; }</style>")

    # Dibujar las líneas de transporte usando df_edges y line_colors
    for _, edge in df_edges.iterrows():
        p1 = coordinates[edge["origin_name"]]
        p2 = coordinates[edge["destination_name"]]
        color = line_colors.get(edge["line"], "#64748b")
        transit_map.generic_layer(
            name="polyline",
            args=[
                [p1, p2],
                {
                    "color": color,
                    "weight": 4 if edge["line"] == "Ecovía" else 6,
                    "opacity": 0.85,
                },
            ],
        )

    # Dibujar los marcadores de estaciones usando df_nodes
    for _, node in df_nodes.iterrows():
        is_transfer = "/" in str(node["network"])
        transit_map.generic_layer(
            name="circleMarker",
            args=[
                [node["lat"], node["lon"]],
                {
                    "radius": 7 if is_transfer else 4,
                    "color": "#0f172a",
                    "weight": 2,
                    "fillColor": "#ffffff" if is_transfer else "#334155",
                    "fillOpacity": 1.0,
                },
            ],
        )


# Diálogo emergente para inicio de sesión y registro (se muestra al cargar la página)
with ui.dialog(value=True).props("persistent") as dialog_login:
    with ui.card().classes("w-96 p-6 gap-3 text-white").style(
        "background-color: #1d2a3f;"
    ):
        with ui.tabs().classes("w-full text-slate-300") as tabs:
            tab_login = ui.tab("Iniciar sesión")
            tab_register = ui.tab("Registrarse")

        with ui.tab_panels(tabs, value=tab_login).classes(
            "w-full bg-transparent text-white"
        ):
            # Pestaña 1: Inicio de sesión
            with ui.tab_panel(tab_login).classes("p-0 pt-3 gap-3 flex flex-col"):
                in_login_email = ui.input("Correo electrónico").props(
                    'outlined bg-color="white"'
                ).classes("w-full")
                in_login_password = ui.input(
                    "Contraseña", password=True, password_toggle_button=True
                ).props('outlined bg-color="white"').classes("w-full")
                ui.button("Entrar", on_click=handle_login).classes(
                    "w-full bg-blue-600 text-white font-bold"
                )

            # Pestaña 2: Registro
            with ui.tab_panel(tab_register).classes("p-0 pt-3 gap-3 flex flex-col"):
                in_reg_name = ui.input("Nombre").props(
                    'outlined bg-color="white"'
                ).classes("w-full")
                in_reg_email = ui.input("Correo electrónico").props(
                    'outlined bg-color="white"'
                ).classes("w-full")
                in_reg_password = ui.input(
                    "Contraseña", password=True, password_toggle_button=True
                ).props('outlined bg-color="white"').classes("w-full")
                ui.button("Crear cuenta", on_click=handle_register).classes(
                    "w-full bg-emerald-600 text-white font-bold"
                )

        ui.separator().classes("bg-slate-600")
        ui.button("Continuar como invitado", on_click=continue_as_guest).props(
            "flat"
        ).classes("w-full text-slate-300")


# Diálogo emergente para ver y editar los datos de la cuenta del usuario
with ui.dialog() as dialog_account:
    with ui.card().classes("w-96 p-6 gap-3 text-white").style(
        "background-color: #1d2a3f;"
    ):
        ui.label("Mi Cuenta").classes("text-2xl font-bold text-white")
        ui.label("Consulta o edita tus datos").classes("text-xs text-slate-400 -mt-2")

        edit_name = ui.input("Nombre").props('outlined bg-color="white"').classes(
            "w-full"
        )
        edit_email = ui.input("Correo electrónico").props(
            'outlined bg-color="white"'
        ).classes("w-full")
        edit_password = ui.input(
            "Contraseña", password=True, password_toggle_button=True
        ).props('outlined bg-color="white"').classes("w-full")

        ui.button("Guardar cambios", on_click=save_account_changes).classes(
            "w-full bg-blue-600 text-white font-bold"
        )
        with ui.row().classes("w-full justify-between mt-1"):
            ui.button("Cerrar sesión", on_click=logout).props("flat").classes(
                "text-red-400 text-xs"
            )
            ui.button("Cerrar", on_click=dialog_account.close).props("flat").classes(
                "text-slate-300 text-xs"
            )


# Diálogo emergente para mostrar información sobre la estación seleccionada en el mapa
with ui.dialog() as dialog_station:
    with ui.card().classes("w-80 p-5 gap-3 text-white").style(
        "background-color: #1d2a3f;"
    ):
        with ui.row().classes("items-center gap-2"):
            ui.icon("place", color="#f59e0b").classes("text-2xl")
            with ui.column():
                lbl_popup_name = ui.label("Estación").classes(
                    "text-lg font-bold text-white leading-tight"
                )
                lbl_popup_network = ui.label("Red: Línea X").classes(
                    "text-xs text-slate-400"
                )

        ui.separator().classes("bg-slate-600")

        ui.button("Fijar como origen", icon="trip_origin", on_click=set_origin).classes(
            "w-full bg-blue-600 text-white font-bold"
        )
        ui.button("Fijar como destino", icon="flag", on_click=set_destination).classes(
            "w-full bg-emerald-600 text-white font-bold"
        )
        ui.button("Cerrar", on_click=dialog_station.close).props("flat").classes(
            "w-full text-slate-300 text-xs"
        )


# Diálogo emergente para elegir o actualizar una parada favorita
with ui.dialog() as dialog_favorite:
    with ui.card().classes("w-80 p-5 gap-3 text-white").style(
        "background-color: #1d2a3f;"
    ):
        lbl_fav_title = ui.label("Configurar parada").classes(
            "text-base font-bold text-white"
        )
        select_fav_station = ui.select(
            sorted(coordinates.keys()),
            label="Selecciona estación",
            with_input=True,
            clearable=True,
        ).props('outlined bg-color="white"').classes("w-full")
        ui.button("Guardar", icon="save", on_click=save_favorite).classes(
            "w-full bg-blue-600 text-white font-bold"
        )
        ui.button("Cancelar", on_click=dialog_favorite.close).props("flat").classes(
            "w-full text-slate-300 text-xs"
        )

ui.run(port=8080)
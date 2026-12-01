from pathlib import Path
from nicegui import ui
import pandas as pd
from astar import astar_algorithm
from database import login, register_user, update_user, update_favorites

# Ruta automática hacia la carpeta 'data' (sube un nivel desde 'src' y entra en 'data')
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / 'data'
LOGO_DIR = BASE_DIR / 'assets' / 'logo_metrorrey.png'

# Leemos los csv de nodos y aristas con su ruta exacta
df_nodos = pd.read_csv(DATA_DIR / 'paradas.csv')
df_aristas = pd.read_csv(DATA_DIR / 'aristas.csv')

#Diccionario que relaciona los nombre de los nodos (estaciones) con sus coordenadas (latitud, longitud)
coordenadas={
    row['nombre']:(row['lat'], row['lon']) 
    for _, row in df_nodos.iterrows()
}

es_transbordo_dict={
    row['nombre']: '/' in str(row['red']) 
    for _, row in df_nodos.iterrows()
}

linea_tramo={}
for _, row in df_aristas.iterrows():
    u, v, linea = row['origen_nombre'], row['destino_nombre'], row['linea']
    linea_tramo[(u,v)] = linea
    linea_tramo[(v,u)] = linea  

#Colores de las líneas del metro
colores_lineas={
    'Línea 1': '#facc15',  # Amarillo
    'Línea 2': "#1FB840",  # Verde oscuro
    'Línea 3': '#dc2626',  # Naranja
    'Ecovía': "#9023b7",  # Morado
    }

capas_ruta=[]

def actualizar_timeline_drawer(ruta, tiempo):
    contenedor_timeline.clear()
    with contenedor_timeline:
        #Cabecera con el timepo total de la ruta
        with ui.row().classes('items-center gap-2 mb-3'):
            ui.icon('directions_subway',color='#f59e0b').classes('text-2xl')
            ui.label(f'Tiempo total: {tiempo} minutos').classes('text-xl font-bold text-amber-500')
        #Tarjeta interior con scroll para las paradas de la ruta
        with ui.scroll_area().classes('w-full flex-grow rounded-xl p-4').style('background-color: #0f172a;'):
            with ui.column().classes('w-full gap-0'):
                linea_anterior=None
                for i, estacion in enumerate(ruta):
                    #Determinar el color de la línea en este punto
                    if i < len(ruta) - 1:
                        linea_actual = linea_tramo.get((estacion, ruta[i + 1]), 'Línea 1')
                    else:
                        linea_actual = linea_anterior or 'Línea 1'
                    color_actual = colores_lineas.get(linea_actual, '#3b82f6')
                    #Si hay un cambio de línea, mostrar un mensaje de transbordo
                    if linea_anterior is not None and linea_actual != linea_anterior:
                        with ui.row().classes('items-stretch no-wrap gap-3'):
                            with ui.column().classes('items-center w-6'):
                                ui.element('div').classes('w-0.5 h-8 border-l-2 border-dashed border-slate-400')
                            with ui.column().classes('justify-center pb-2'):
                                ui.label(f'Transbordo a {linea_actual}').classes('text-xs italic text-slate-400')
                    #Fila de la estación(círculo, línea vertical y nombre de la estación)
                    with ui.row().classes('items-stretch no-wrap gap-x-3 gap-y-0'):
                        #Columna izquierda con punto de estacion y segmento conector
                        with ui.column().classes('items-center w-6 gap-0'):
                            ui.element('div').classes('w-4 h-4 rounded-full border-2 border-white shrink-0').style(
                                f'background-color: {color_actual};'
                            )
                            if i < len(ruta) - 1:
                                ui.element('div').classes('w-1 flex-grow min-h-[28px] -mt-0.5 -mb-0.5').style(
                                    f'background-color: {color_actual};'
                                )
                        #Columna derecha con el nombre de la estación
                        with ui.column().classes('pb-4 gap-0'):
                            ui.label(estacion).classes('text-sm font-bold text-amber-400 leading-tight')
                            if i==0:
                                ui.label(f'Origen').classes('text-xs text-slate-400')
                            elif i==len(ruta)-1:
                                ui.label(f'Destino').classes('text-xs text-slate-400')
                    linea_anterior = linea_actual



usuario_actual = None  # Variable global para almacenar el usuario que ha iniciado sesión

FAVORITOS_CONFIG = [
    ('fav_house', 'Casa', 'house'),
    ('fav_work', 'Trabajo', 'work'),
    ('fav_1', 'Favorita 1', 'star'),
    ('fav_2', 'Favorita 2', 'star'),
]
campo_fav_editando=None

def abrir_editor_favorito(campo, etiqueta, valor_actual):
    global campo_fav_editando
    campo_fav_editando = campo
    lbl_fav_titulo.set_text(f'Configurar parada: {etiqueta}')
    select_fav_estacion.set_value(valor_actual)
    dialog_favorito.open()

def guardar_favorito():
    global usuario_actual
    if not usuario_actual or not campo_fav_editando:
        return
    estacion = select_fav_estacion.value
    actualizado = update_favorites(usuario_actual.id, campo_fav_editando, estacion)
    if actualizado:
        usuario_actual = actualizado
        panel_usuario.refresh()
        ui.notify('Parada favorita guardad', type='positive')
    dialog_favorito.close()

favoritos_abierto = False

@ui.refreshable
def panel_usuario():
    global favoritos_abierto
    with ui.column().classes('w-full gap-2'):
        #Barra superior de sesión/cuenta
        with ui.row().classes('w-full items-center justify-between bg-slate-900 p-2 rounded-lg border-slate-700'):
            if usuario_actual is None:
                ui.label('Modo: Invitado').classes('text-xs text-slate-300')
                ui.button('Iniciar sesión', icon = 'login', on_click=lambda: dialog_login.open())\
                .props('dense flat').classes('text-amber-400 text-xs')
            else:
                ui.label(f'Bienvenido, {usuario_actual.name}').classes('text-xs font-bold text-white truncate')
                ui.button('Cuenta', icon='manage_accounts', on_click=abrir_cuenta)\
                    .props('dense flat').classes('text-amber-400 text-xs')
        
        #Lista de 4 paradas favoritas
        if usuario_actual is not None:
            with ui.expansion(
                'Mis paradas favoritas',
                icon='star',
                value=favoritos_abierto,
                on_value_change=lambda e: globals().update(favoritos_abierto=e.value)
            ).props('dense header-class="text-xs font-semibold text-amber-400 px-3 py-2"').classes(
                'w-full bg-slate-900 rounded-lg border border-slate-700 text-white'
            ):
                with ui.column().classes('w-full p-2 pt-0 gap-1.5'):
                    for campo, etiqueta, icono in FAVORITOS_CONFIG:
                        estacion_guardada=getattr(usuario_actual, campo, None)
                        with ui.row().classes('w-full items-center justify-between no-wrap bg-slate-800/80 px-2 py-1 rounded'):
                            #Zona 
                            accion_click = (
                                (lambda est = estacion_guardada: abrir_dialogo_estacion(est))
                                if estacion_guardada
                                else (lambda c=campo, et=etiqueta: abrir_editor_favorito(c,et,None))
                            )
                            with ui.row().on('click',accion_click).classes('items-center gap-2 flex-grow min-w-0 cursor-pointer'):
                                ui.icon(icono,color='#f59e0b').classes('text-base shrink-0')
                                with ui.column().classes('gap-0 min-w-0'):
                                    ui.label(etiqueta).classes('text-[11px] text-slate-400 leading-none')
                                    ui.label(estacion_guardada or 'Sin asignar').classes(
                                        'text-xs font-medium truncate ' + ('text-white' if estacion_guardada else 'text-slate-500 italic')
                                        )

                            ui.button(
                                icon='edit',
                                on_click=lambda c=campo, et=etiqueta, est=estacion_guardada: abrir_editor_favorito(c,et,est)        
                            ).props('dense flat round size=xs').classes('text-slate-400 hover:text-amber-400 shrink-0')

def ejecutar_login():
    global usuario_actual
    email = (in_login_email.value or '').strip()
    password = (in_login_password.value or '').strip()
    if not email or not password:
        ui.notify('Por favor, complete todos los campos.', type='warning')
        return

    user = login(email, password)
    if user:
        usuario_actual = user
        panel_usuario.refresh()
        ui.notify(f'Bienvenido, {user.name}!', type='positive')
        dialog_login.close()
    else:
        ui.notify('Usuario o contraseña incorrectos.', type='negative')

def ejecutar_registro():
    global usuario_actual
    nombre = (in_reg_name.value or '').strip()
    email = (in_reg_email.value or '').strip()
    password = (in_reg_password.value or '').strip()
    mobility = in_reg_mobility.value

    if not nombre or not email or not password:
        ui.notify('Por favor, complete todos los campos.', type='warning')
        return

    try:
        user = register_user(nombre, email, password, mobility)
        usuario_actual = user
        panel_usuario.refresh()
        ui.notify(f'Usuario {user.name} registrado exitosamente!', type='positive')
        dialog_login.close()
    except ValueError as e:
        ui.notify(str(e), type='negative')

def continuar_sin_login():
    global usuario_actual
    usuario_actual = None
    panel_usuario.refresh()
    dialog_login.close()

def abrir_cuenta():
    edit_name.set_value(usuario_actual.name)
    edit_email.set_value(usuario_actual.email)
    edit_password.set_value(usuario_actual.password)
    edit_mobility.set_value(usuario_actual.reduced_mobility)
    dialog_cuenta.open()

def guardar_cambio_cuenta():
    global usuario_actual
    nombre = (edit_name.value or '').strip()
    email = (edit_email.value or '').strip()
    password = (edit_password.value or '').strip()
    mobility = edit_mobility.value

    if not nombre or not email or not password:
        ui.notify('Por favor, complete todos los campos.', type='warning')
        return

    try:
        actualizado = update_user(usuario_actual.id, nombre, email, password, mobility)
        if actualizado:
            usuario_actual = actualizado
            panel_usuario.refresh()
            ui.notify('Cuenta actualizada exitosamente!', type='positive')
            dialog_cuenta.close()
    except ValueError as e:
        ui.notify(str(e), type='negative')

def cerrar_sesion():
    global usuario_actual
    usuario_actual = None
    panel_usuario.refresh()
    dialog_cuenta.close()
    ui.notify('Sesión cerrada.', type='info')

#Diccionario que relaciona el nombre de la estación con su red (Línea 1, Línea 2, Línea 3)
red_estacion={
    row['nombre']: str(row['red'])
    for _, row in df_nodos.iterrows()
}
estacion_elegida=None

def abrir_dialogo_estacion(nombre_estacion):
    global estacion_elegida
    estacion_elegida = nombre_estacion
    lbl_popup_nombre.set_text(estacion_elegida)
    lbl_popup_res.set_text(f'Red: {red_estacion.get(estacion_elegida, "")}')
    dialog_estacion.open()


def hacer_click_en_estacion(estacion):
    global estacion_elegida
    lat_click=estacion.args['latlng']['lat']
    lon_click=estacion.args['latlng']['lng']

    #Buscamos la estación más cercana a las coordenadas del click
    mejor_estacion=None
    menor_distancia=float('inf')
    for nombre, (lat, lon) in coordenadas.items():
        distancia=(lat-lat_click)**2+(lon-lon_click)**2
        if distancia<menor_distancia:
            menor_distancia=distancia
            mejor_estacion=nombre

    #Umbral de distancia adaptado al zoom para que coincida con el tamaño del puntero
    umbral = (0.0035 * (2**(12 - mapa.zoom)))**2
    if mejor_estacion and menor_distancia <= umbral:
        estacion_elegida=mejor_estacion
        lbl_popup_nombre.set_text(estacion_elegida)
        lbl_popup_res.set_text(f'Red: {red_estacion.get(estacion_elegida, "")}')
        dialog_estacion.open()

def fijar_origen():
    if estacion_elegida:
        select_origen.set_value(estacion_elegida)
        ui.notify(f'Origen: {estacion_elegida}', type='info')
    dialog_estacion.close()

def fijar_destino():
    if estacion_elegida:
        select_destino.set_value(estacion_elegida)
        ui.notify(f'Destino: {estacion_elegida}', type='info')
    dialog_estacion.close()

def limpiar_panel():
    global capas_ruta
    select_origen.set_value(None)
    select_destino.set_value(None)
    for capa in capas_ruta:
        mapa.remove_layer(capa)
    capas_ruta.clear()
    drawer_ruta.hide()

def invertir_sentido():
    origen_actual=select_origen.value
    destino_actual=select_destino.value
    select_origen.set_value(destino_actual)
    select_destino.set_value(origen_actual)

def trazar_ruta_optima():
    global capas_ruta
    origen = select_origen.value
    destino= select_destino.value

    if not origen or not destino:
        ui.notify('Por favor, seleccione un origen y un destino.', type='warning')
        return
    if origen == destino:
        ui.notify('El origen y el destino no pueden ser iguales.', type='warning')
        return

    ruta, tiempo = astar_algorithm(origen, destino)
    for capa in capas_ruta:
        mapa.remove_layer(capa)
    capas_ruta.clear()

    puntos_ruta = [coordenadas[estacion] for estacion in ruta]
    linea_azul = mapa.generic_layer(
        name = 'polyline',
        args = [puntos_ruta, {'color': '#2563eb', 'weight': 9, 'opacity': 0.95}]
    )
    capas_ruta.append(linea_azul)

    for i, estacion in enumerate(ruta):
        lat, lon = coordenadas[estacion]
        es_transbordo = es_transbordo_dict.get(estacion, False)
        punto = mapa.generic_layer(
            name='circleMarker',
            args=[
                [lat, lon],
                {
                    'radius': 7 if es_transbordo else 5,
                    'color': "#1e293b",
                    'weight': 2,
                    'fillColor': '#ffffff' if es_transbordo else '#334155',
                    'fillOpacity': 1.0,
                }
            ]
        )
        capas_ruta.append(punto)
    
    actualizar_timeline_drawer(ruta, tiempo)
    drawer_ruta.show()

ui.page_title('Metrorrey - Ruta Óptima')
ui.query('.nicegui-content').classes('p-0')

drawer_ruta = ui.right_drawer(value=False, fixed=True).classes(
   'w-80 p-4 flex flex-col justify-between text-white').style('background-color: #1e293b;')
with drawer_ruta:
    contenedor_timeline = ui.column().classes('w-full flex-grow overflow-hidden gap-2')
    ui.button('Cerrar',on_click=drawer_ruta.hide).classes(
        'w-full mt-3 font-bold text-slate-200'
    ).style('background-color: #451a1a;')

with ui.row().classes('w-full h-screen no-wrap p-0 gap-0 bg-slate-100'):
    with ui.card().classes('w-96 h-full p-6 rounded-none flex flex-col no-wrap justify-between overflow-y-auto gap-4 text-white').style('background-color: #1e293b;'):
        with ui.column().classes('w-full gap-4'):
            ui.image(LOGO_DIR).classes('w-full mb-2 rounded-lg')

            panel_usuario()

            nombres_estaciones = sorted(coordenadas.keys())
            select_origen = ui.select(nombres_estaciones, label='Origen', with_input=True).props('outlined bg-color="white"').classes('w-full')
            ui.button(icon='swap_vert', on_click=invertir_sentido)\
                .props('round dense flat')\
                .classes('self-center -my-2 text-amber-400 hover:bg-slate-800')\
                .tooltip('Invertir origen y destino')
            select_destino = ui.select(nombres_estaciones, label='Destino', with_input=True).props('outlined bg-color="white"').classes('w-full')
            with ui.row().classes('w-full gap-2 no-wrap'):
                ui.button('Buscar', on_click=trazar_ruta_optima).classes('flex-1 bg-blue-600 text-white text-xs py-2.5')
                ui.button('Limpiar' , on_click=limpiar_panel).props('outline').classes('flex-1 text-slate-300 text-xs py-2.5')
                
        #Leyenda inferior
        with ui.column().classes('gap-1 text-xs text-slate-600'):
            ui.label('● Línea 1 (Talleres - Exposición)').style('color: #facc15; font-weight: bold;')
            ui.label('● Línea 2 (Sendero - Zaragoza)').style('color: #1FB840; font-weight: bold;')
            ui.label('● Línea 3 (Zaragoza - Hosp. Metropolitano)').style('color: #f87171; font-weight: bold;')
            ui.label('● Ecovía (Lincoln - Valle Soleado)').style('color: #9023b7; font-weight: bold;')
            ui.link('Página oficial de Metrorrey','https://www.metrorrey.mx/', new_tab=True).classes('text-sky-400 hover:underline mt-2 font-medium')

    #Panel con el mapa de Monterrey
    mapa = ui.leaflet(center=(25.7100, -100.3100), zoom=12).classes('flex-grow h-full rounded-xl shadow-md')
    mapa.on('map-click', hacer_click_en_estacion)
    ui.add_head_html('<style>.leaflet-interactive { cursor: pointer !important; }</style>')

    #Dibujamos las líneas del metro usando df_aristas y colores_lineas
    for _, arista in df_aristas.iterrows():
        p1 = coordenadas[arista['origen_nombre']]
        p2 = coordenadas[arista['destino_nombre']]
        color = colores_lineas.get(arista['linea'], '#64748b')
        mapa.generic_layer(
            name='polyline',
            args=[[p1, p2], {'color': color, 'weight': (4 if arista['linea'] == 'Ecovía' else 6), 'opacity': 0.85}]
        )

    #Dibujar las estaciones usando df_nodos 
    for _, nodo in df_nodos.iterrows():
        es_transbordo = '/' in str(nodo['red'])
        mapa.generic_layer(
            name='circleMarker',
            args=[
                [nodo['lat'], nodo['lon']],
                {
                    'radius': 7 if es_transbordo else 4,
                    'color': '#0f172a',
                    'weight': 2,
                    'fillColor': '#ffffff' if es_transbordo else '#334155',
                    'fillOpacity': 1.0,
                    }
                ]
            )


#Dialogo emergente para iniciar sesion, registarse(Aparece al iniciar la pagina)

with ui.dialog(value=True).props('persistent') as dialog_login:
    with ui.card().classes('w-96 p-6 gap-3 text-white').style('background-color: #1e293b;'):
        with ui.tabs().classes('w-full text-slate-300') as tabs:
            tab_login = ui.tab('Iniciar sesión')
            tab_registro = ui.tab('Registrarse')

        with ui.tab_panels(tabs, value=tab_login).classes('w-full bg-transparent text-white'):
            # Pestaña 1: Login
            with ui.tab_panel(tab_login).classes('p-0 pt-3 gap-3 flex flex-col'):
                in_login_email = ui.input('Correo electrónico').props('outlined bg-color="white"').classes('w-full')
                in_login_password = ui.input('Contraseña', password=True, password_toggle_button=True) \
                    .props('outlined bg-color="white"').classes('w-full')
                ui.button('Entrar', on_click=ejecutar_login).classes('w-full bg-blue-600 text-white font-bold')

            # Pestaña 2: Registro
            with ui.tab_panel(tab_registro).classes('p-0 pt-3 gap-3 flex flex-col'):
                in_reg_name = ui.input('Nombre').props('outlined bg-color="white"').classes('w-full')
                in_reg_email = ui.input('Correo electrónico').props('outlined bg-color="white"').classes('w-full')
                in_reg_password = ui.input('Contraseña', password=True, password_toggle_button=True) \
                    .props('outlined bg-color="white"').classes('w-full')
                in_reg_mobility = ui.checkbox('Movilidad reducida').classes('text-slate-200')
                ui.button('Crear cuenta', on_click=ejecutar_registro).classes('w-full bg-emerald-600 text-white font-bold')

        ui.separator().classes('bg-slate-600')
        ui.button('Continuar como invitado', on_click=continuar_sin_login).props('flat').classes('w-full text-slate-300')


# Dialogo emergente para mostrar y editar los datos de la cuenta del usuario
with ui.dialog() as dialog_cuenta:
    with ui.card().classes('w-96 p-6 gap-3 text-white').style('background-color: #1e293b;'):
        ui.label('Mi Cuenta').classes('text-2xl font-bold text-white')
        ui.label('Consulta o edita tus datos').classes('text-xs text-slate-400 -mt-2')

        edit_name = ui.input('Nombre').props('outlined bg-color="white"').classes('w-full')
        edit_email = ui.input('Correo electrónico').props('outlined bg-color="white"').classes('w-full')
        edit_password = ui.input('Contraseña', password=True, password_toggle_button=True) \
            .props('outlined bg-color="white"').classes('w-full')
        edit_mobility = ui.checkbox('Movilidad reducida').classes('text-slate-200')

        ui.button('Guardar cambios', on_click=guardar_cambio_cuenta).classes('w-full bg-blue-600 text-white font-bold')
        with ui.row().classes('w-full justify-between mt-1'):
            ui.button('Cerrar sesión', on_click=cerrar_sesion).props('flat').classes('text-red-400 text-xs')
            ui.button('Cerrar', on_click=dialog_cuenta.close).props('flat').classes('text-slate-300 text-xs')

#Ventana emergente para mostrar información de la estación seleccionada en el mapa
with ui.dialog() as dialog_estacion:
    with ui.card().classes('w-80 p-5 gap-3 text-white').style('background-color: #1e293b;'):
        with ui.row().classes('items-center gap-2'):
            ui.icon('place', color='#f59e0b').classes('text-2xl')
            with ui.column():
                lbl_popup_nombre = ui.label('Estación').classes('text-lg font-bold text-white leading-tight')
                lbl_popup_res = ui.label('Red: Línea X').classes('text-xs text-slate-400')

        ui.separator().classes('bg-slate-600')

        ui.button('Fijar como origen',icon ='trip_origin', on_click=fijar_origen).classes('w-full bg-blue-600 text-white font-bold')
        ui.button('Fijar como destino', icon='flag', on_click=fijar_destino).classes('w-full bg-emerald-600 text-white font-bold')
        ui.button('Cerrar', on_click=dialog_estacion.close).props('flat').classes('w-full text-slate-300 text-xs')


#Ventana emergente para elegir o cambiar una parada favorita
with ui.dialog() as dialog_favorito:
    with ui.card().classes('w-80 p-5 gap-3 text-white').style('background-color: #1e293b;'):
        lbl_fav_titulo = ui.label('Configurar parada').classes('text-base font-bold text-white')
        select_fav_estacion = ui.select(
            sorted(coordenadas.keys()),
            label='Selecciona estación',
            with_input=True,
            clearable=True
        ).props('outlined bg-color="white"').classes('w-full')
        ui.button('Guardar', icon='save', on_click=guardar_favorito).classes('w-full bg-blue-600 text-white font-bold')
        ui.button('Cancelar', on_click=dialog_favorito.close).props('flat').classes('w-full text-slate-300 text-xs')

ui.run(port=8080)
import streamlit as st
from data import cargar_datos, filtrar_parametros, calcular_biomasa_y_potencial, obtener_cultivos_en_radio, preprocesamiento 
from data import acotar_datos, calcular_distancia, aplicar_agrupamiento_hdbscan, url_cultivos, url_potencial, url_plantas
import data as dd
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import folium
import random
import streamlit.components.v1 as components
st.set_page_config(page_title="🌱 Potencial Energético Biomasa", layout="wide")

#cultivos_df, potencial_df, plantas_df = cargar_datos(url_cultivos, url_potencial, url_plantas)
# Sidebar para navegar
st.sidebar.title("Navegación")
opcion = st.sidebar.radio("Ir a:", ["🏠 Inicio", "📊 Cálculo", "📍 Geolocalización","🧠 Machine Learning",])

# ==============================
# Inicio
# ==============================

if opcion == "🏠 Inicio":
    c1,c2 = st.columns([0.7,0.3])
    with c2:
        st.image("talento tech.png", use_container_width=True)
    st.image('fotos.jpg',width=3200)
    st.write(f" <b>OBJETIVO GENERAL</b></h3>", unsafe_allow_html=True)
    st.write(f"<b>Desarrollar una herramienta de visualización que identifique posibles HUBs de suministro de Biomasa Residual para la alimentación de procesos térmicos industriales</b></h6>", unsafe_allow_html=True)

# ==============================
# 2. Cálculo Biomasa
# ==============================
elif opcion == "📊 Cálculo":
    st.header("Cálculo")
    st.sidebar.header("Parámetros de filtrado")

    with st.status("Cargando datos...", expanded=True) as status:
        # Cargar los datos desde las URLs
        cultivos_df, potencial_df, plantas_df = cargar_datos(url_cultivos, url_potencial, url_plantas)
        
        if cultivos_df is not None and potencial_df is not None:
            status.update(label="Datos cargados correctamente.", state="complete", expanded=False)
            st.success("Datos cargados correctamente.")
        else:
            status.update(label="Hubo un problema con la carga de los datos.", state="error", expanded=True)
            st.error("Hubo un problema con la carga de los datos.")
            st.stop()

    # El resto del código de la interfaz de usuario puede ir aquí
    # Una vez que los datos se han cargado, ya no es necesario el `status`
    años_disponibles = sorted(cultivos_df['AÑO'].unique())
    año = st.sidebar.selectbox("Seleccionar Año de Producción", años_disponibles, index=17)
   
    st.write(f"<h5>1-) Año seleccionado: {año}</b></h6>",unsafe_allow_html=True)

    cultivos_ano = sorted(cultivos_df[cultivos_df['AÑO'] == año]['CULTIVO'].unique())
    cultivos_seleccionados = st.sidebar.multiselect("Seleccionar Cultivo(s)", cultivos_ano)
    
    residuos_disponibles = []
    if cultivos_seleccionados:
        for cultivo in cultivos_seleccionados:
            residuos_disponibles.extend(
                potencial_df[potencial_df['Fuente de biomasa'].str.contains(cultivo)]['Tipo de residuo'].unique()
            )
    residuos_seleccionados = st.sidebar.multiselect("Seleccionar Residuo(s)", residuos_disponibles)
    st.write(f"<h5>3-) Residuos seleccionados: {residuos_seleccionados}</b></h6>",unsafe_allow_html=True)

    departamentos_disponibles = []
    if cultivos_seleccionados:
    # Filtramos los departamentos donde esos cultivos están sembrados
        departamentos_disponibles = cultivos_df[cultivos_df['CULTIVO'].isin(cultivos_seleccionados)]['DEPARTAMENTO'].unique()
        # Filtro de Departamento - Mostrar solo los departamentos donde los cultivos seleccionados se siembran
        departamento_seleccionado = st.sidebar.multiselect("Seleccionar Departamento", departamentos_disponibles)
    # Mostrar los departamentos seleccionados
    st.write(f"<h5>4-) Departamentos seleccionados: {', '.join(departamento_seleccionado)}</h5>", unsafe_allow_html=True) 

   
    # Verificar si todos los datos están seleccionados para habilitar el botón "Histograma"
    if cultivos_seleccionados and residuos_seleccionados and departamento_seleccionado:
        # Crear el botón de "Histograma"
        histograma_button = st.sidebar.button("Generar Histogramas")

        if histograma_button:
            # Llamada a la función de cálculo con los datos filtrados
            biomasa_, potenciales_, residuos_ = calcular_biomasa_y_potencial(año, cultivos_seleccionados, residuos_seleccionados, departamento_seleccionado, cultivos_df, potencial_df)
            #st.write(biomasa_.head(100))
            #st.write(potenciales_.head(100))
            #st.write(residuos_.head(50))
            # Crear dos columnas para los histogramas
            col1, col2 = st.columns(2)

            # 1. Histograma de biomasa en la primera columna
            with col1:
                st.markdown("<h3 style='text-align: center;'>Biomasa</h3>", unsafe_allow_html=True)
                fig, ax = plt.subplots()

                ax.barh(biomasa_['Departamento'], biomasa_['Biomasa'], color='green')
                ax.set_xlabel('Biomasa (miles de toneladas)')
                ax.set_title('Distribución de Biomasa por Departamento')
                # Usar escala en millones (1e6)
                #ax.xaxis.set_major_formatter(ticker.FuncFormatter(lambda x, _: f'{x*1e-3:.0f}'))
                # Ticks principales
                #max_valor = biomasa_df.max()
                #ax.set_xticks(np.arange(0, max_valor, 25e3))
                plt.grid(True, axis='x', linestyle='--', alpha=0.7)
                st.pyplot(fig)

            # 2. Histograma de Potencial Energético en la segunda columna
            with col2:
                st.markdown("<h3 style='text-align: center;'>Potencial Energético</h3>", unsafe_allow_html=True)
                fig, ax = plt.subplots()
                ax.barh(potenciales_['Departamento'], potenciales_['Potencial Energético'], color='blue')
                ax.set_xlabel('Potencial Energético (TJ)')
                ax.set_title('Distribución de Potencial Energético por Departamento')
                plt.grid(True, axis='x', linestyle='--', alpha=0.7)
                st.pyplot(fig)
    st.write(cultivos_df.head())


# ==============================
# 2. Geolocalización
# ==============================
elif opcion == "📍 Geolocalización":
    st.header("Cultivos y Plantas")
    
    # Cargar los datos
    cultivos_g, potencial_g, plantas_g = cargar_datos(url_cultivos, url_potencial, url_plantas)
    colores = ['green', 'blue',  'purple', 'orange', 'yellow', 'darkgreen', 'cadetblue']
    #st.write(plantas_g.head())
    # Crear un mapa base centrado en Colombia
    mapa = folium.Map(location=[4.5709, -74.2973], zoom_start=6)

    # Sidebar para seleccionar los cultivos y plantas
    st.sidebar.header("Seleccionar filtros")
    años_disponibles = sorted(cultivos_g['AÑO'].unique())
    año_seleccionado = st.sidebar.selectbox("Seleccionar Año de Producción", años_disponibles)
    cultivos_seleccionados = st.sidebar.multiselect("Seleccionar Cultivo(s)", cultivos_g['CULTIVO'].unique())
    #plantas_seleccionadas = st.sidebar.multiselect("Seleccionar Plantas Térmicas", plantas_g['NOMBRE'].unique())

    # Asignar un color a cada cultivo
    cultivo_colores = {cultivo: colores[i % len(colores)] for i, cultivo in enumerate(cultivos_seleccionados)}

    st.write("### Colores Asignados a las Plantas y los Cultivos:")
    st.write("###### PLANTAS TÉRMICAS: <span style='color:red;'>rojo</span>", unsafe_allow_html=True)

    for cultivo, color in cultivo_colores.items():
     st.write(f"**{cultivo}**: <span style='color:{color};'>{color}</span>", unsafe_allow_html=True)

    # Filtrar los cultivos seleccionados
    for _, cultivo in cultivos_g[(cultivos_g['AÑO'] == año_seleccionado) & (cultivos_g['CULTIVO'].isin(cultivos_seleccionados))].iterrows():
        color_cultivo = cultivo_colores[cultivo['CULTIVO']]  # Obtener el color para el cultivo
        folium.CircleMarker(
            location=[cultivo['LATITUD'], cultivo['LONGITUD']],
            radius=1,  # Tamaño del círculo
            color=color_cultivo,  # Color del círculo
            fill=True,  # Rellenar el círculo
            fill_color=color_cultivo,  # Relleno con el mismo color
            fill_opacity=0.7,  # Transparencia del relleno
            #popup=f"Cultivo: {cultivo['CULTIVO']}<br>Departamento: {cultivo['DEPARTAMENTO']}"
        ).add_to(mapa)

    # Mostrar todas las plantas térmicas sin filtro
    for _, planta in plantas_g.iterrows():
        folium.CircleMarker(
            location=[planta['LATITUD'], planta['LONGITUD']],
            radius=3,  # Tamaño del círculo
            color="red",  # Color del círculo
            fill=True,  # Rellenar el círculo
            fill_color="blue",  # Relleno con el mismo color
            fill_opacity=0.7,  # Transparencia del relleno
            popup=f"Planta: {planta['NOMBRE']}<br>Potencial Energético: {planta['CAPACIDAD NETA [MW]']}"
        ).add_to(mapa)

    # Mostrar el mapa en Streamlit
    components.html(mapa._repr_html_(), height=600)


# ==============================
# Machine Learning
# ==============================
elif opcion == "🧠 Machine Learning":
    st.header("Determinación de HUB'S")
    st.sidebar.header("Parámetros de filtrado")

    # Cargar los datos desde las URLs
    cultivos_m, potencial_m, plantas_m = cargar_datos(url_cultivos, url_potencial, url_plantas)
    #st.write(cultivos_m.head())
    #st.write(potencial_m.head())
    # Filtro de Año
    kaños_disponibles = sorted(cultivos_m['AÑO'].unique())
    kaño_seleccionado = st.sidebar.selectbox("Seleccionar Año de Producción", kaños_disponibles, index=17)
    st.write(f"<h5>1-) Año seleccionado: {kaño_seleccionado}</b></h6>",unsafe_allow_html=True)
    
    # Filtro de Cultivos basado en el año seleccionado
    kcultivos_ano = sorted(cultivos_m[cultivos_m['AÑO'] == kaño_seleccionado]['CULTIVO'].unique())
    kdepartamentos_disponibles = sorted(cultivos_m[cultivos_m['AÑO'] == kaño_seleccionado]['DEPARTAMENTO'].unique())
    #st.write(f"<h5>2-) <b>Departamentos{kaño_seleccionado}: {', '.join(kdepartamentos_disponibles)}</b></h5>", unsafe_allow_html=True)

    kcultivos_seleccionados = st.sidebar.multiselect("Seleccionar Cultivo(s)", kcultivos_ano)
    st.write(f"<h5>2-) <b>Cultivos seleccionados: {kcultivos_seleccionados}</b></h6>", unsafe_allow_html=True)
    
    kresiduos_disponibles = []
    if kcultivos_seleccionados:
        for cultivo in kcultivos_seleccionados:
            kresiduos_disponibles.extend(
                potencial_m[potencial_m['Fuente de biomasa'].str.contains(cultivo)]['Tipo de residuo'].unique()
            )
    kresiduos_seleccionados = st.sidebar.multiselect("Seleccionar Residuo(s)", kresiduos_disponibles)
    st.write(f"<h5>3-) Residuos seleccionados: {kresiduos_seleccionados}</b></h6>",unsafe_allow_html=True)
    # Filtrar los cultivos: Preprocesar y calcular biomasa y potencial
    
    biomasa_m, potencial_m, residuos_m = calcular_biomasa_y_potencial(kaño_seleccionado, kcultivos_seleccionados, kresiduos_seleccionados, kdepartamentos_disponibles, cultivos_m, potencial_m)
    

    # Agregar un slider para permitir al usuario seleccionar un valor de biomasa mínima
    if biomasa_m is not None and not biomasa_m.empty:
        biomasa_minima = st.slider(
            "Selecciona el valor mínimo de biomasa (en toneladas)", 
            min_value=int(biomasa_m['Biomasa'].min()),  # Valor mínimo de biomasa en el DataFrame
            max_value=int(biomasa_m['Biomasa'].max()),  # Valor máximo de biomasa en el DataFrame
            value=4000,  # Valor por defecto
            step=50,  # Paso de 100 toneladas
        )


        if biomasa_minima is not None and not biomasa_m.empty:
            cultivos_filtrados = biomasa_m[biomasa_m['Biomasa'] > biomasa_minima]
            st.success(f"Se han filtrado {len(cultivos_filtrados)} cultivos con Producción mayor a 4000 toneladas.")
            st.write(biomasa_m.head(50))
#########################
#########################
            st.sidebar.header("Parámetros HDBSCAN")
            cultivos_t, potencial_t, plantas_t = cargar_datos(url_cultivos, url_potencial, url_plantas)

        # Filtro de Año
            años_disponibles = sorted(cultivos_t['AÑO'].unique())
            año_seleccionado = st.sidebar.selectbox("Año de Producción para HDBSCAN", años_disponibles, index=17)
            st.write(f"<h5>1-) Año seleccionado: {año_seleccionado}</b></h6>",unsafe_allow_html=True)

        # Filtro de Cultivos basado en el año seleccionado
            cultivos_ano = sorted(cultivos_t[cultivos_t['AÑO'] == año_seleccionado]['CULTIVO'].unique())
            cultivos_seleccionados = st.sidebar.multiselect("Seleccionar Cultivo(s) para HDBSCAN", cultivos_ano)
            st.write(f"<h5>2-) <b>Cultivos seleccionados: {cultivos_seleccionados}</b></h6>", unsafe_allow_html=True)
            
        # Agregar un slider para permitir al usuario seleccionar un valor de biomasa mínima
            if biomasa_m is not None and not biomasa_m.empty:
                biomasa_minimaX = st.slider("Selecciona el valor mínimo de PRODUCCIÓN (en toneladas)", 
                    min_value=int(biomasa_m['Biomasa'].min()),  # Valor mínimo de biomasa en el DataFrame
                    max_value=int(biomasa_m['Biomasa'].max()),  # Valor máximo de biomasa en el DataFrame
                    value=4000,  # Valor por defecto
                    step=50,  # Paso de 100 toneladas
                )
        # Preprocesar los datos: filtrar cultivos y normalizar la biomasa
            cultivos_filtrados = acotar_datos(cultivos_t, año_seleccionado, cultivos_seleccionados, biomasa_minimaX)

            # Aplicar HDBSCAN para obtener los hubs
            cultivos_filtrados = aplicar_agrupamiento_hdbscan(cultivos_filtrados)

##########################
##########################
            
            mapa = folium.Map(location=[4.5709, -74.2973], zoom_start=6)

            for _, planta in plantas_t.iterrows():
                cultivos_t, potencial_t, plantas_t = cargar_datos(url_cultivos, url_potencial, url_plantas)
                # Obtener cultivos cercanos a la planta dentro de 50 km
                cultivos_filtrados = cultivos_filtrados
                cultivos_en_radio = obtener_cultivos_en_radio(planta, cultivos_filtrados, radio=50)
                
                # Verificar que cultivos_en_radio no esté vacío
                if not cultivos_en_radio.empty:
                    # Calcular biomasa total de los cultivos en el radio
                    biomasa_total = cultivos_en_radio['PRODUCCIÓN (t)'].sum()

                    # Encontrar el cultivo con mayor y menor biomasa
                    cultivo_max_biomasa = cultivos_en_radio.loc[cultivos_en_radio['PRODUCCIÓN (t)'].idxmax()]
                    cultivo_min_biomasa = cultivos_en_radio.loc[cultivos_en_radio['PRODUCCIÓN (t)'].idxmin()]

                    # Ajustar el radio de la planta según la biomasa
                    biomasa = 4000  # Ejemplo de valor de biomasa

                    # Condicional para verificar si la biomasa es mayor a 20000
                    if biomasa < 10000:
                         biomasa_total = biomasa / 100
                    else:
                        biomasa_total = biomasa /100 # Si no, biomasa_total es igual a biomasa sin cambios
                    
                    radio_planta = biomasa_total  # Ajustar el radio del círculo según la biomasa total
                    
                    # Representar los hubs en el mapa
                    folium.Circle(
                        location=[planta['LATITUD'], planta['LONGITUD']],
                        radius=max(radio_planta, 1),  # Establecer un valor mínimo de radio (0.01) para asegurar que todas las plantas se muestren
                        color='blue',
                        fill=True,
                        fill_color='blue',
                        fill_opacity=0.6,
                        popup=f"Planta: {planta['NOMBRE']}<br>Biomasa Total: {biomasa_total} toneladas<br>"
                            f"Num. de Cultivos: {len(cultivos_en_radio)}<br>"
                            f"Cultivo con Mayor Biomasa: {cultivo_max_biomasa['CULTIVO']} ({cultivo_max_biomasa['PRODUCCIÓN (t)']} t)<br>"
                            f"Cultivo con Menor Biomasa: {cultivo_min_biomasa['CULTIVO']} ({cultivo_min_biomasa['PRODUCCIÓN (t)']} t)"
                    ).add_to(mapa)

            # Mostrar el mapa en Streamlit
            components.html(mapa._repr_html_(), height=600)

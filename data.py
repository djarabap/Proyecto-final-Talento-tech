import pandas as pd
from geopy.distance import geodesic
from sklearn.preprocessing import StandardScaler
from geopy.distance import geodesic

# ==============================
# 1. CARGA DE BASES DE DATOS
# ==============================
url_cultivos = 'https://raw.githubusercontent.com/djarabap/Proyecto-final-Talento-tech/refs/heads/main/base_datos_acotada.csv'
url_potencial = 'https://raw.githubusercontent.com/djarabap/Proyecto-final-Talento-tech/refs/heads/main/potencial_acotado.csv'
url_plantas = 'https://raw.githubusercontent.com/djarabap/Proyecto-final-Talento-tech/refs/heads/main/plantas_termicas.csv'

def cargar_datos(ruta_cultivos, ruta_potencial, ruta_plantas):
    try:     
        cultivos_df = pd.read_csv(ruta_cultivos)
        potencial_df = pd.read_csv(ruta_potencial)
        plantas_df = pd.read_csv(ruta_plantas)
        print('Datos cargados correctamente')
        return cultivos_df, potencial_df, plantas_df
    except Exception as e:
        print('Error al cargar los archivos: {e}')
        return None, None, None



# ==============================
# 2. FILTRADO DE BASES DE DATOS
# ==============================
def filtrar_parametros(cultivos_df, potencial_df):
   
    # Filtro de Año - Seleccionar el año disponible
    años_disponibles = sorted(cultivos_df['AÑO'].unique())

    # Filtrar cultivos según el año seleccionado
    cultivos_seleccionados = sorted(cultivos_df[cultivos_df['AÑO'] == años_disponibles]['CULTIVO'].unique())

    # Filtrar el tipo de residuo en función de los cultivos seleccionados
    residuos_seleccionados = []
    if cultivos_seleccionados:
        residuos_seleccionados = potencial_df[potencial_df['Fuente de biomasa'].isin(cultivos_seleccionados)]['Tipo de residuo'].unique()

    # Filtrar departamentos según los cultivos seleccionados
    departamentos_disponibles = []
    if cultivos_seleccionados:
        departamentos_disponibles = cultivos_df[cultivos_df['CULTIVO'].isin(cultivos_seleccionados)]['DEPARTAMENTO'].unique()

    return años_disponibles, cultivos_seleccionados, residuos_seleccionados, departamentos_disponibles

# ==============================
# 2. FILTRADO DE HISTOGRAMA
# ==============================
def calcular_biomasa_y_potencial(año_seleccionado, cultivos_seleccionados, residuos_seleccionados, departamentos_seleccionados, cultivos_df, potencial_df):
    # Asegurarse de que departamentos_seleccionados sea una lista
    if isinstance(departamentos_seleccionados, str):
        departamentos_seleccionados = [departamentos_seleccionados]  # Si es un solo valor, convertirlo a lista

    # Filtrar los cultivos seleccionados y departamentos por el año seleccionado
    df_cultivos = cultivos_df[cultivos_df['CULTIVO'].isin(cultivos_seleccionados) & 
                              (cultivos_df['AÑO'] == año_seleccionado)]
    df_cultivos = df_cultivos[df_cultivos['DEPARTAMENTO'].isin(departamentos_seleccionados)]
    
    # Filtrar los residuos que corresponden a los cultivos seleccionados y residuos seleccionados
    df_residuos = potencial_df[potencial_df['Fuente de biomasa'].isin(cultivos_seleccionados) & 
                               potencial_df['Tipo de residuo'].isin(residuos_seleccionados)]
    
    # Inicializar los resultados
    biomasa_resultados = []
    potencial_resultados = []
    
    # Recorrer cada cultivo y calcular biomasa y potencial energético
    for _, cultivo_row in df_cultivos.iterrows():
        for _, residuo_row in df_residuos.iterrows():
            if cultivo_row['CULTIVO'] == residuo_row['Fuente de biomasa']:
                # Obtener los datos relevantes
                area = cultivo_row['ÁREA SEMBRADA (ha)']  # Área sembrada en hectáreas
                rendimiento = cultivo_row['RENDIMIENTO (t/ha)']  # Rendimiento en toneladas por hectárea
                mrs = residuo_row['Mrs']  # Factor de residuo
                pegeo = residuo_row['PEGeo']  # Potencial energético (PCI)
                
                # Calcular biomasa
                biomasa =  area * rendimiento *mrs
                biomasa_resultados.append({'Departamento': cultivo_row['DEPARTAMENTO'], 'Biomasa': biomasa})
                
                # Calcular potencial energético
                potencial_energetico = area * rendimiento * pegeo
                potencial_resultados.append({'Departamento': cultivo_row['DEPARTAMENTO'], 'Potencial Energético': potencial_energetico})
    
    # Convertir los resultados a DataFrames
    biomasa_df = pd.DataFrame(biomasa_resultados)
    potencial_df = pd.DataFrame(potencial_resultados)
    residuos_df = pd.DataFrame(df_residuos)
    return biomasa_df, potencial_df, residuos_df


# ==============================
# 3. FILTRADO PARA HUBS
# ==============================

def preprocesamiento(cultivos_df, produccion=4000):

    # Filtrar los cultivos con biomasa mayor a la biomasa mínima
    cultivos_filtrados = cultivos_df[cultivos_df['PRODUCCIÓN (t)'] > produccion]
    
    # Normalizar la biomasa para asignar radios entre 10 km (para cultivos con baja biomasa) y 60 km (para cultivos con alta biomasa)
    biomasa_max = cultivos_filtrados['PRODUCCIÓN (t)'].max()
    biomasa_min = cultivos_filtrados['PRODUCCIÓN (t)'].min()
    
    # Normalizamos la biomasa
    cultivos_filtrados['radio'] = 10 + (cultivos_filtrados['PRODUCCIÓN (t)'] - biomasa_min) / (biomasa_max - biomasa_min) * (60 - 10)
    
    return cultivos_filtrados

def calcular_distancia(cultivo, planta):
    
    return geodesic((cultivo['LATITUD'], cultivo['LONGITUD']), (planta['LATITUD'], planta['LONGITUD'])).km


# ==============================
# 4. MODELO MACHINE LEARNING
# ==============================

def acotar_datos(cultivos_df, año_seleccionado, cultivos_seleccionados, biomasa_minima=40):

    # Filtrar los cultivos por el año seleccionado
    cultivos_por_año = cultivos_df[cultivos_df['AÑO'] == año_seleccionado]

    # Filtrar los cultivos seleccionados
    cultivos_seleccionados_df = cultivos_por_año[cultivos_por_año['CULTIVO'].isin(cultivos_seleccionados)]

    
    # Filtrar los cultivos con producción mayor a la biomasa mínima
    cultivos_filtrados = cultivos_seleccionados_df[cultivos_seleccionados_df['PRODUCCIÓN (t)'] > biomasa_minima]
    
    return cultivos_filtrados


def calcular_distancia(cultivo, planta):
    
    return geodesic((cultivo['LATITUD'], cultivo['LONGITUD']), (planta['LATITUD'], planta['LONGITUD'])).km


def obtener_cultivos_en_radio(planta, cultivos_df, radio=50):
    cultivos_en_radio = []
    for _, cultivo in cultivos_df.iterrows():
        distancia = calcular_distancia(cultivo, planta)
        if distancia <= radio:
            cultivos_en_radio.append(cultivo)
    return pd.DataFrame(cultivos_en_radio)

# APLICAR EL MODELO HDBSCAN
def aplicar_agrupamiento_hdbscan(cultivos_df):
    
    from sklearn.preprocessing import StandardScaler
    import hdbscan
    from sklearn.preprocessing import MinMaxScaler

    # Extraer coordenadas geográficas de los cultivos
    coords_cultivos = cultivos_df[['LATITUD', 'LONGITUD']].values
    scaler = MinMaxScaler()
    coords_scaled = scaler.fit_transform(coords_cultivos)

    # Aplicar HDBSCAN para agrupar los cultivos
    clusterer = hdbscan.HDBSCAN(min_cluster_size=5, metric='haversine')  # Usamos 'haversine' para distancia geográfica
    cultivos_df['cluster'] = clusterer.fit_predict(coords_scaled)
    
    return cultivos_df

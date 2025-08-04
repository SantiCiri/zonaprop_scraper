import datetime
import os
import re

def remove_host_from_url(url):
    host_regex = r'(^https?://)(.*/)'
    return re.sub(host_regex, '', url)

def get_filename_from_datetime(base_url, extension):
    base_url_without_host = remove_host_from_url(base_url)
    return f'data/{base_url_without_host}-{datetime.datetime.now().strftime("%Y-%m-%d-%H-%M-%S")}.{extension}'

def save_df_to_csv(df, filename):
    parent = os.path.dirname(filename)
    
    # Crear el directorio si no existe
    if parent and not os.path.exists(parent):
        os.makedirs(parent)
    df.to_csv(filename, index=False)

def extract_neigbourhood(url):
    """Extrae el nombre del barrio desde la URL de Zonaprop"""
    match = re.search(r'-venta-([a-zA-Z\-]+)', url)
    if match:
        barrio = match.group(1)
        # Eliminamos información extra como cantidad de habitaciones o metros cuadrados
        barrio = re.sub(r'-(\d+|habitaciones|mas|m2|cubiertos).*', '', barrio)
        return barrio.strip('-')
    return None

def parse_zonaprop_url(url):
    return url.replace('.html', '')

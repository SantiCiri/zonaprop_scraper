import re
import time
from selenium.common.exceptions import TimeoutException
from bs4 import BeautifulSoup
from selenium import webdriver
import requests
from requests.exceptions import ReadTimeout
import tempfile
import logging
from selenium.webdriver.common.by import By
import json
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

logging.basicConfig(
    filename='scraper.log', 
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
PAGE_URL_SUFFIX = '-pagina-'
HTML_EXTENSION = '.html'

FEATURE_UNIT_DICT = {}

LABEL_DICT = {
    'POSTING_CARD_PRICE' : 'price',
    'expensas' : 'expenses',
    'POSTING_CARD_LOCATION' : 'location',
    'POSTING_CARD_DESCRIPTION' : 'description',
}

class Scraper:
    def __init__(self, browser, base_url):
        self.browser = browser
        self.base_url = base_url
        logging.info("Scraper inicializado con base_url: %s", base_url)

    def scrap_page(self, page_number):
        if page_number == 1:
            page_url = f'{self.base_url}{HTML_EXTENSION}'
            logging.info("Scrapeando página: %s", page_url)
        else:
            page_url = f'{self.base_url}{PAGE_URL_SUFFIX}{page_number}{HTML_EXTENSION}'

        logging.info(f'Scraping URL: {page_url}')
        page = self.browser.get_text(page_url)
        soup = BeautifulSoup(page, 'lxml')
        estate_posts = soup.find_all('div', attrs={'class': 'postingCard-module__posting-top'})
        estates = [self.parse_estate(post) for post in estate_posts]
        logging.info("Extraídos %d estates de la página %d", len(estates), page_number)
        return estates

    def scrap_website(self):
        page_number = 1
        estates = []
        estates_scraped = 0
        estates_quantity = self.get_estates_quantity()
        logging.info("Total de propiedades detectadas: %d", estates_quantity)
        while estates_scraped < estates_quantity:
            logging.info(f'Scraping page {page_number}')
            estates += self.scrap_page(page_number)
            page_number += 1
            estates_scraped = len(estates)
            logging.info("Total de propiedades scrapeadas hasta ahora: %d", estates_scraped)
            time.sleep(0.3)
        return estates

    def get_estates_quantity(self):
        page_url = f'{self.base_url}{HTML_EXTENSION}'
        logging.info("Obteniendo cantidad total de propiedades desde: %s", page_url)
        page = self.browser.get_text(page_url)
        #match = re.search(r'^\s*(\d{1,5})\s+\w+\s+en\s+venta', page)
        # Aislar los títulos dentro de las etiquetas <h1> con la clase "postingsTitle-module__title"
        titulos = re.findall(r'<h1 class="postingsTitle-module__title">([^<]+)</h1>', page)
        # Extraer el primer número de cada título
        numeros = [re.search(r'\d+', titulo).group() for titulo in titulos]
        if len(numeros) > 0:
            return int(numeros[0])
        logging.warning("No se pudo encontrar la cantidad de propiedades en venta.")
        return 0
    
    def parse_estate(self, estate_post):
        try:
            estate = {}
            estate['url'] = self.extract_url(estate_post)
            estate['price'] = self.extract_text(estate_post, 'div', {'data-qa': 'POSTING_CARD_PRICE'})
            estate['location'] = self.extract_text(estate_post, 'h2', {'data-qa': 'POSTING_CARD_LOCATION'})
            lat, lon, features = self.extract_coordinates(estate['url'])
            estate['latitude'] = lat
            estate['longitude'] = lon
            estate.update(features)
            logging.info("Scrapeado exitosamente: %s", estate)
        except TimeoutException:
            logging.warning(f"Tiempo de espera agotado para estate post {estate_post}. Pasando a la siguiente.")
        except requests.ConnectionError:
            logging.error(f"Error de conexión para estate post {estate_post}. Reintentando en 5 segundos...")
            time.sleep(5)  # Espera 5 segundos antes de reintentar
            return self.parse_estate(estate_post)  # Reintenta la conexión llamando de nuevo a la función
        return estate

    def extract_url(self, estate_post):
        BASE_URL = "https://www.zonaprop.com.ar"
        url_element = estate_post.find_parent('div', attrs={'data-to-posting': True})
        if url_element:
            url = url_element['data-to-posting']
            if url.startswith("/"):  # Si es una URL relativa, la convertimos en absoluta
                url = BASE_URL + url
            return url
        return None

    def extract_text(self, soup, tag, attrs):
        element = soup.find(tag, attrs=attrs)
        return element.get_text(strip=True) if element else None

    def extract_coordinates(self, estate_url, max_retries=2):
        time.sleep(1)
        lat, lon = None, None
        logging.info("Extrayendo coordenadas de %s", estate_url)
        retries = 0
        extra_features = {}
        
        while retries < max_retries:
            driver = None
            try:
                # Usa un directorio temporal para cada ejecución
                options = webdriver.ChromeOptions()
                options.add_argument(f'--user-data-dir={tempfile.mkdtemp()}')
                driver = webdriver.Chrome(options=options)
                driver.get(estate_url)
            except ReadTimeout:
                logging.error("ReadTimeoutError en %s. Reintentando en 5 minutos...", estate_url)
                retries += 1
                time.sleep(300)  # Espera 5 minutos
            except Exception as e:
                logging.error("Error inesperado en %s: %s", estate_url, str(e))
                break
            # Extraer coordenadas desde el mapa
            if driver:
                try:
                    # 1) Esperar que la imagen del mapa sea clickable
                    map_img = WebDriverWait(driver, timeout).until(
                        EC.element_to_be_clickable((By.ID, "static-map"))
                    )

                    # 2) Hacer click para que se exponga la capa de marcadores
                    try:
                        map_img.click()
                    except Exception:
                        # fallback: click por JavaScript (útil si el elemento está cubierto)
                        driver.execute_script("arguments[0].click();", map_img)

                    # 3) Esperar que aparezca un gmp-advanced-marker con atributo position
                    #    (selector CSS que busca el tag y que tenga el atributo position)
                    marker = WebDriverWait(driver, timeout).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, "gmp-advanced-marker[position]"))
                    )

                    # 4) Intentar leer directamente el atributo position
                    pos = marker.get_attribute("position")
                    if pos:
                        m = re.search(r'\s*(-?\d+(?:\.\d+)?),\s*(-?\d+(?:\.\d+)?)\s*', pos)
                        if m:
                            lat, lon = map(float, m.groups())
                    if not lat:
                        # 5) Si no vino en el atributo, buscar en outerHTML del marker
                        outer = marker.get_attribute("outerHTML") or ""
                        m = re.search(r'position=["\']\s*(-?\d+(?:\.\d+)?),\s*(-?\d+(?:\.\d+)?)\s*["\']', outer)
                        if m:
                            lat, lon = map(float, m.groups())
                    if not lat:
                        # 6) Fallback final: buscar cualquier position="lat,lon" en la página
                        page = driver.page_source
                        m = re.search(r'position=["\']\s*(-?\d+(?:\.\d+)?),\s*(-?\d+(?:\.\d+)?)\s*["\']', page)
                        if m:
                            lat, lon = map(float, m.groups())

                except Exception as e:
                    logging.error(f"Error extrayendo coordenadas: {e}")
                
                # Extraer fecha de publicación y visualizaciones
                published_days_ago = None
                views = None
                try:
                    user_views_div = driver.find_element(By.ID, "user-views")
                    text_elements = user_views_div.find_elements(By.TAG_NAME, "p")
                    for elem in text_elements:
                        text = elem.text
                        if "Publicado hace" in text:
                            published_days_ago = text
                            logging.info(f'published_days_ago = {published_days_ago}')
                        elif "visualizaciones" in text:
                            views = int(re.search(r'\d+', text).group())
                            logging.info(f'views = {views}')
                except Exception as e:
                    logging.warning(f"Error extrayendo información de publicación: {e}")
                
                driver.quit()
                
                # Extraer características adicionales con BeautifulSoup
                estate_page = self.browser.get_text(estate_url)
                soup = BeautifulSoup(estate_page, 'lxml')
                feature_list = soup.find('ul', {'id': 'section-icon-features-property'})
                if feature_list:
                    for feature in feature_list.find_all('li', {'class': 'icon-feature'}):
                        icon = feature.find('i')
                        value = re.search(r'\d+', feature.get_text(strip=True))  # Extraer solo el número
                        if icon and value:
                            feature_name = icon.get('class')[0]  # Usa la clase del ícono como nombre de columna
                            extra_features[feature_name] = value.group()
                
                # Extraer descripción
                section_desc = soup.find('section', class_='article-section article-section-description')
                if section_desc:
                    react_desc = section_desc.find('div', id='reactDescription')
                    if react_desc:
                        section_text = react_desc.get_text(" ", strip=True)
                        extra_features["section_description"] = section_text
                
                #logging.info(f'extra_features = {extra_features}')
                
                # Incluir visualizaciones y publicado hace en extra_features
                if published_days_ago is not None:
                    extra_features["published_days_ago"] = published_days_ago
                if views is not None:
                    extra_features["views"] = views
                return lat, lon, extra_features

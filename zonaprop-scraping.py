import sys
import pandas as pd
import datetime
from src import utils
from src.browser import Browser
from src.scraper import Scraper

def main(urls):
    dfs=[]
    for url in urls:
        try: tipo_propiedad=url[len("https://www.zonaprop.com.ar/"):url.index("-venta")]
        except:tipo_propiedad=url[len("https://www.zonaprop.com.ar/"):url.index("-alquiler")]
        base_url = utils.parse_zonaprop_url(url)
        browser = Browser()
        scraper = Scraper(browser, base_url)
        estates = scraper.scrap_website()
        df = pd.DataFrame(estates)
        df["tipo_propiedad"]=tipo_propiedad
        dfs.append(df)
    print('Scraping finished !!!')
    print('Saving data to csv file')
    full_df=pd.concat(dfs)
    date=datetime.datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
    neighbourhood=utils.extract_neigbourhood(url)
    filename=f"data/{neighbourhood}/scrap_{date}.csv"
    utils.save_df_to_csv(full_df, filename)
    print(f'Data saved to {filename}')

if __name__ == '__main__':
    try:
        urls = sys.argv[1]
        urls=[urls]
    except:
        urls = ['https://www.zonaprop.com.ar/departamentos-alquiler-q-buenos-aires.html']
    main(urls)

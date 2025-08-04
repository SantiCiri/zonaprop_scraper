# 🏡 Zonaprop Scraper

This project enables automated scraping of properties for sale listed on Zonaprop, extracting data such as location, price, geographic coordinates, views, publication date, and key features of each property. The data is saved in `.csv` files, ready for analysis.

## 🚀 Features

* Full scraping of properties by type and location.
* Extraction of coordinates, views, and publication date for each listing.
* Collection of additional features (square meters, rooms, bathrooms, etc.).
* Automatic saving to CSV files with timestamp and neighborhood name.
* Supports multiple URLs.
* Optional automatic IP rotation using Windscribe VPN.

## 🛠️ Run the scraper

```bash
python zonaprop-scraping.py "https://www.zonaprop.com.ar/casas-venta-san-carlos-de-bariloche.html"
```

## 📦 Data extracted from each listing

* URL
* Price
* Location
* Coordinates (lat/lon)
* Extended description
* Days since publication
* Number of views
* Icon-based features (rooms, bathrooms, garage, etc.)

## You can then make EDA out of the extracted data
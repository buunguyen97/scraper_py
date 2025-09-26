import requests
from bs4 import BeautifulSoup
import csv
import time
import random
from urllib.parse import urljoin
import re

class SimpleScraper:
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        })
        
    def get_products(self, url, max_pages=2):
        products = []
        
        for page in range(1, max_pages + 1):
            print(f"Scraping page {page}...")
            
            page_url = f"{url}?page={page}"
            
            try:
                response = self.session.get(page_url)
                soup = BeautifulSoup(response.content, 'html.parser')
                
                links = soup.select('a[href*="/i/"]')
                
                for link in links:
                    href = link.get('href')
                    if href and '/i/' in href:
                        full_url = urljoin('https://www.redbubble.com', href)
                        if full_url not in products:
                            products.append(full_url)
                
                print(f"Found {len(links)} products on page {page}")
                
            except Exception as e:
                print(f"Error on page {page}: {e}")
                
            time.sleep(random.uniform(3, 6))
            
        return products[:20]  # Limit to 20 products
    
    def scrape_product(self, url):
        try:
            response = self.session.get(url)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            title = soup.find('h1')
            title = title.get_text().strip() if title else "Unknown"
            
            price = 0
            price_elem = soup.select_one('[data-testid="price"], .price')
            if price_elem:
                price_text = price_elem.get_text()
                price_match = re.search(r'[\d.]+', price_text)
                if price_match:
                    price = float(price_match.group())
            
            images = []
            for img in soup.select('img'):
                src = img.get('src')
                if src and 'product' in src:
                    images.append(src)
            
            return {
                'title': title,
                'price': price,
                'image': images[0] if images else ''
            }
            
        except Exception as e:
            print(f"Error scraping {url}: {e}")
            return None
    
    def save_to_csv(self, products, filename='products.csv'):
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Title', 'Price', 'Image'])
            
            for i, url in enumerate(products, 1):
                print(f"Scraping product {i}/{len(products)}")
                
                product = self.scrape_product(url)
                if product:
                    writer.writerow([
                        product['title'],
                        product['price'],
                        product['image']
                    ])
                
                time.sleep(random.uniform(2, 4))
        
        print(f"Saved to {filename}")

if __name__ == "__main__":
    scraper = SimpleScraper()
    
    print("Starting scraper...")
    products = scraper.get_products("https://www.redbubble.com/shop/mens-clothing", max_pages=2)
    
    print(f"Found {len(products)} products total")
    scraper.save_to_csv(products, "redbubble_simple.csv")
    
    print("Done!")
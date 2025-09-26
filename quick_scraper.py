from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
import csv
import time
import re

class QuickScraper:
    def __init__(self):
        options = Options()
        options.add_argument('--disable-logging')
        options.add_argument('--log-level=3')
        options.add_argument('--headless')  # Chạy ẩn
        self.driver = webdriver.Chrome(options=options)
        
    def scrape_10_products(self, url):
        print("Getting 10 products...")
        
        self.driver.get(url)
        time.sleep(3)
        
        # Cuộn để load sản phẩm
        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)
        
        # Lấy 10 link đầu tiên
        links = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/i/"]')
        product_links = []
        
        for link in links:
            href = link.get_attribute('href')
            if href and '/i/' in href and len(product_links) < 10:
                product_links.append(href)
        
        print(f"Found {len(product_links)} products")
        
        # Cào từng sản phẩm
        products = []
        for i, link in enumerate(product_links, 1):
            print(f"Scraping {i}/10...")
            
            try:
                self.driver.get(link)
                time.sleep(2)
                
                title = self.driver.find_element(By.TAG_NAME, "h1").text.strip()
                
                price = 0
                try:
                    price_elem = self.driver.find_element(By.CSS_SELECTOR, '[data-testid="price"], .price')
                    price_text = price_elem.text
                    price_match = re.search(r'[\d.]+', price_text)
                    if price_match:
                        price = float(price_match.group())
                except:
                    pass
                
                products.append({
                    'title': title,
                    'price': price,
                    'url': link
                })
                
            except Exception as e:
                print(f"Error: {e}")
            
            time.sleep(1)
        
        self.driver.quit()
        return products
    
    def save_csv(self, products, filename='quick_10_products.csv'):
        with open(filename, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(['Handle', 'Title', 'Vendor', 'Type', 'Price', 'Status'])
            
            for i, product in enumerate(products, 1):
                handle = re.sub(r'[^a-zA-Z0-9-]', '-', product['title'].lower()).strip('-')
                writer.writerow([
                    handle,
                    product['title'],
                    'Redbubble',
                    'T-Shirt',
                    product['price'],
                    'active'
                ])
        
        print(f"Saved {len(products)} products to {filename}")

if __name__ == "__main__":
    scraper = QuickScraper()
    products = scraper.scrape_10_products("https://www.redbubble.com/shop/mens-clothing")
    scraper.save_csv(products)
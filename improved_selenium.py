from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import csv
import time
import random
import re

class ImprovedSeleniumScraper:
    def __init__(self):
        self.driver = self.setup_driver()
        
    def setup_driver(self):
        options = Options()
        options.add_argument('--disable-logging')
        options.add_argument('--log-level=3')
        options.add_argument('--disable-extensions')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_experimental_option('excludeSwitches', ['enable-logging'])
        
        return webdriver.Chrome(options=options)
    
    def get_product_links(self, base_url, max_pages=2):
        product_links = set()
        
        for page in range(1, max_pages + 1):
            print(f"Scraping page {page}...")
            
            page_url = f"{base_url}?page={page}"
            self.driver.get(page_url)
            time.sleep(3)
            
            # Cuộn để load hết sản phẩm
            for _ in range(3):
                self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(1)
            
            # Tìm link sản phẩm
            links = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/i/"]')
            
            page_products = set()
            for link in links:
                href = link.get_attribute('href')
                if href and '/i/' in href and 'works/' not in href:
                    page_products.add(href)
            
            product_links.update(page_products)
            print(f"Page {page}: {len(page_products)} products")
            
            time.sleep(random.uniform(2, 4))
        
        return list(product_links)
    
    def scrape_product(self, product_url):
        try:
            self.driver.get(product_url)
            
            # Đợi trang load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "h1"))
            )
            
            # Lấy title
            title = ""
            try:
                title_elem = self.driver.find_element(By.TAG_NAME, "h1")
                title = title_elem.text.strip()
            except:
                pass
            
            # Lấy description - thử nhiều selector
            description = ""
            desc_selectors = [
                '[data-testid="product-description"]',
                '.product-description',
                '.description',
                'meta[name="description"]'
            ]
            
            for selector in desc_selectors:
                try:
                    if selector.startswith('meta'):
                        elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                        description = elem.get_attribute('content')
                    else:
                        elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                        description = elem.text.strip()
                    if description:
                        break
                except:
                    continue
            
            # Lấy giá
            price = 0
            price_selectors = [
                '[data-testid="price"]',
                '.price',
                '[class*="price"]',
                '[data-price]'
            ]
            
            for selector in price_selectors:
                try:
                    elem = self.driver.find_element(By.CSS_SELECTOR, selector)
                    price_text = elem.text
                    price_match = re.search(r'[\d.]+', price_text)
                    if price_match:
                        price = float(price_match.group())
                        break
                except:
                    continue
            
            # Lấy hình ảnh thật - tránh placeholder
            images = []
            img_elements = self.driver.find_elements(By.CSS_SELECTOR, 'img')
            
            for img in img_elements:
                src = img.get_attribute('src')
                if (src and 
                    'redbubble.net' in src and 
                    'image.' in src and
                    not src.startswith('data:image') and
                    any(keyword in src for keyword in ['product', 'artwork', 'design'])):
                    images.append(src)
            
            # Nếu không có ảnh thật, thử data-src
            if not images:
                for img in img_elements:
                    data_src = img.get_attribute('data-src')
                    if (data_src and 
                        'redbubble.net' in data_src and
                        not data_src.startswith('data:image')):
                        images.append(data_src)
            
            return {
                'title': title,
                'description': description[:200] if description else "High quality graphic design",
                'price': price,
                'images': images[:3],
                'url': product_url
            }
            
        except Exception as e:
            print(f"Error scraping {product_url}: {e}")
            return None
    
    def create_csv_row(self, product, index):
        if not product:
            return None
            
        handle = re.sub(r'[^a-zA-Z0-9-]', '-', product['title'].lower()).strip('-')
        
        return {
            'Handle': handle,
            'Title': product['title'],
            'Body (HTML)': f'<p>{product["description"]}</p>',
            'Vendor': 'Redbubble',
            'Product Category': 'Apparel & Accessories > Clothing > Shirts & Tops',
            'Type': 'T-Shirt',
            'Tags': 'Redbubble, Graphic Tee, Art',
            'Published': 'TRUE',
            'Option1 Name': 'Size',
            'Option1 Value': 'M',
            'Option2 Name': '',
            'Option2 Value': '',
            'Option3 Name': '',
            'Option3 Value': '',
            'Variant SKU': f"{handle}-{index:03d}",
            'Variant Grams': '150',
            'Variant Inventory Tracker': 'shopify',
            'Variant Inventory Qty': '50',
            'Variant Inventory Policy': 'deny',
            'Variant Fulfillment Service': 'manual',
            'Variant Price': str(product['price']),
            'Variant Compare At Price': '',
            'Variant Requires Shipping': 'TRUE',
            'Variant Taxable': 'TRUE',
            'Variant Barcode': '',
            'Image Src': product['images'][0] if product['images'] else '',
            'Image Position': '1',
            'Image Alt Text': product['title'],
            'Gift Card': 'FALSE',
            'SEO Title': product['title'],
            'SEO Description': product['description'][:160],
            'Status': 'active'
        }
    
    def scrape_to_csv(self, base_url, output_file='improved_redbubble.csv', max_pages=2, max_products=None):
        try:
            print("Starting improved scraper...")
            
            product_links = self.get_product_links(base_url, max_pages)
            
            if max_products:
                product_links = product_links[:max_products]
            
            print(f"Will scrape {len(product_links)} products")
            
            headers = [
                'Handle', 'Title', 'Body (HTML)', 'Vendor', 'Product Category', 'Type', 'Tags', 'Published',
                'Option1 Name', 'Option1 Value', 'Option2 Name', 'Option2 Value', 'Option3 Name', 'Option3 Value',
                'Variant SKU', 'Variant Grams', 'Variant Inventory Tracker', 'Variant Inventory Qty',
                'Variant Inventory Policy', 'Variant Fulfillment Service', 'Variant Price', 'Variant Compare At Price',
                'Variant Requires Shipping', 'Variant Taxable', 'Variant Barcode', 'Image Src', 'Image Position',
                'Image Alt Text', 'Gift Card', 'SEO Title', 'SEO Description', 'Status'
            ]
            
            with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=headers)
                writer.writeheader()
                
                for i, url in enumerate(product_links, 1):
                    print(f"Scraping product {i}/{len(product_links)}")
                    
                    product = self.scrape_product(url)
                    if product:
                        row = self.create_csv_row(product, i)
                        if row:
                            writer.writerow(row)
                    
                    time.sleep(random.uniform(3, 6))
            
            print(f"Completed! Data saved to {output_file}")
            
        finally:
            self.driver.quit()

if __name__ == "__main__":
    print("Choose number of products:")
    print("1. 5 products")
    print("2. 10 products")
    print("3. All products (up to 50)")
    
    choice = input("Enter choice (1-3): ")
    
    if choice == "1":
        max_products = 5
        filename = "redbubble_5_products.csv"
    elif choice == "2":
        max_products = 10
        filename = "redbubble_10_products.csv"
    else:
        max_products = None
        filename = "redbubble_all_products.csv"
    
    scraper = ImprovedSeleniumScraper()
    scraper.scrape_to_csv(
        "https://www.redbubble.com/shop/mens-clothing",
        filename,
        max_pages=3,
        max_products=max_products
    )
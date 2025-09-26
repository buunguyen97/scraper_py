from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import csv
import time
import random
import re

class RedbubbleSeleniumScraper:
    def __init__(self):
        self.driver = self.setup_driver()
        
    def setup_driver(self):
        """Thiết lập Chrome driver với các tùy chọn chống phát hiện"""
        options = Options()
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-blink-features=AutomationControlled')
        options.add_experimental_option("excludeSwitches", ["enable-automation"])
        options.add_experimental_option('useAutomationExtension', False)
        options.add_argument('--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36')
        
        driver = webdriver.Chrome(options=options)
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
        
        return driver
    
    def random_delay(self, min_delay=3, max_delay=7):
        """Delay ngẫu nhiên"""
        time.sleep(random.uniform(min_delay, max_delay))
    
    def scroll_page(self):
        """Cuộn trang để load thêm sản phẩm"""
        self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)
    
    def get_product_links(self, base_url, max_pages=3):
        """Lấy danh sách link sản phẩm qua các trang"""
        product_links = set()
        
        for page in range(1, max_pages + 1):
            print(f"Đang cào trang {page}...")
            
            # Đi đến trang cụ thể
            page_url = f"{base_url}?page={page}"
            self.driver.get(page_url)
            self.random_delay(3, 5)
            
            # Cuộn xuống để load hết sản phẩm
            for _ in range(3):
                self.scroll_page()
                self.random_delay(1, 2)
            
            # Tìm sản phẩm trong trang
            try:
                selectors = [
                    'a[href*="/i/"]',
                    'a[data-testid="product-link"]',
                    '.ProductCard a'
                ]
                
                page_products = set()
                for selector in selectors:
                    links = self.driver.find_elements(By.CSS_SELECTOR, selector)
                    for link in links:
                        href = link.get_attribute('href')
                        if href and '/i/' in href and 'works/' not in href:
                            page_products.add(href)
                
                product_links.update(page_products)
                print(f"Trang {page}: {len(page_products)} sản phẩm")
                
                # Nếu không có sản phẩm mới, dừng
                if not page_products:
                    print(f"Không có sản phẩm ở trang {page}")
                    break
                    
            except Exception as e:
                print(f"Lỗi trang {page}: {e}")
            
            self.random_delay(3, 6)
        
        print(f"Tổng: {len(product_links)} sản phẩm")
        return list(product_links)
    
    def scrape_product(self, product_url):
        """Cào thông tin sản phẩm"""
        try:
            self.driver.get(product_url)
            
            # Đợi trang load
            WebDriverWait(self.driver, 10).until(
                EC.presence_of_element_located((By.TAG_NAME, "h1"))
            )
            
            # Trích xuất thông tin
            title = self.get_text_safe('h1')
            description = self.get_text_safe('[data-testid="product-description"]') or self.get_text_safe('.product-description')
            
            # Tìm giá
            price = 0
            price_elements = self.driver.find_elements(By.CSS_SELECTOR, '[data-testid="price"], .price, [class*="price"]')
            for elem in price_elements:
                price_text = elem.text
                price_match = re.search(r'[\d,]+\.?\d*', price_text.replace(',', ''))
                if price_match:
                    price = float(price_match.group())
                    break
            
            # Tìm hình ảnh
            images = []
            img_elements = self.driver.find_elements(By.CSS_SELECTOR, 'img')
            for img in img_elements:
                src = img.get_attribute('src')
                if src and any(keyword in src.lower() for keyword in ['product', 'image', 'artwork']):
                    images.append(src)
            
            return {
                'title': title,
                'description': description,
                'price': price,
                'images': images[:3],
                'url': product_url
            }
            
        except Exception as e:
            print(f"Lỗi khi cào {product_url}: {e}")
            return None
    
    def get_text_safe(self, selector):
        """Lấy text an toàn từ selector"""
        try:
            element = self.driver.find_element(By.CSS_SELECTOR, selector)
            return element.text.strip()
        except:
            return ""
    
    def create_csv_row(self, product, index):
        """Tạo dòng CSV"""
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
            'Variant SKU': f"{handle}-{index:03d}",
            'Variant Grams': '150',
            'Variant Inventory Tracker': 'shopify',
            'Variant Inventory Qty': '50',
            'Variant Inventory Policy': 'deny',
            'Variant Fulfillment Service': 'manual',
            'Variant Price': str(product['price']),
            'Variant Requires Shipping': 'TRUE',
            'Variant Taxable': 'TRUE',
            'Image Src': product['images'][0] if product['images'] else '',
            'Image Position': '1',
            'Image Alt Text': product['title'],
            'Gift Card': 'FALSE',
            'SEO Title': product['title'],
            'SEO Description': product['description'][:160],
            'Status': 'active'
        }
    
    def scrape_to_csv(self, base_url, output_file='redbubble_selenium.csv', max_pages=3):
        """Cào và xuất CSV"""
        try:
            print("Bắt đầu cào với Selenium...")
            
            # Lấy danh sách sản phẩm
            product_links = self.get_product_links(base_url, max_pages)
            print(f"Sẽ cào {len(product_links)} sản phẩm")
            
            # Headers CSV
            headers = [
                'Handle', 'Title', 'Body (HTML)', 'Vendor', 'Product Category', 'Type', 'Tags', 'Published',
                'Option1 Name', 'Option1 Value', 'Variant SKU', 'Variant Grams', 'Variant Inventory Tracker', 
                'Variant Inventory Qty', 'Variant Inventory Policy', 'Variant Fulfillment Service', 
                'Variant Price', 'Variant Requires Shipping', 'Variant Taxable', 'Image Src', 
                'Image Position', 'Image Alt Text', 'Gift Card', 'SEO Title', 'SEO Description', 'Status'
            ]
            
            with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
                writer = csv.DictWriter(csvfile, fieldnames=headers)
                writer.writeheader()
                
                for i, url in enumerate(product_links, 1):
                    print(f"Cào sản phẩm {i}/{len(product_links)}")
                    
                    product = self.scrape_product(url)
                    if product:
                        row = self.create_csv_row(product, i)
                        if row:
                            writer.writerow(row)
                    
                    self.random_delay(5, 10)
            
            print(f"Hoàn thành! Dữ liệu lưu tại {output_file}")
            
        finally:
            self.driver.quit()

# Sử dụng
if __name__ == "__main__":
    scraper = RedbubbleSeleniumScraper()
    scraper.scrape_to_csv(
        "https://www.redbubble.com/shop/mens-clothing",
        "redbubble_mens_selenium.csv",
        max_pages=3
    )
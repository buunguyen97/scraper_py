import requests
from bs4 import BeautifulSoup
import csv
import time
import random
from urllib.parse import urljoin
import json
import re

class RedbubbleScraper:
    def __init__(self):
        self.session = requests.Session()
        self.setup_session()
        
    def setup_session(self):
        """Thiết lập session với headers giống trình duyệt thật"""
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Cache-Control': 'max-age=0'
        }
        self.session.headers.update(headers)
        
    def random_delay(self, min_delay=2, max_delay=5):
        """Delay ngẫu nhiên giữa các request"""
        time.sleep(random.uniform(min_delay, max_delay))
        
    def get_product_links(self, base_url, max_pages=5):
        """Lấy danh sách link sản phẩm từ trang danh mục với phân trang"""
        product_links = []
        
        for page in range(1, max_pages + 1):
            print(f"Đang cào trang {page}...")
            
            # Redbubble sử dụng offset thay vì page
            offset = (page - 1) * 36  # 36 sản phẩm mỗi trang
            url = f"{base_url}?ref=shop_search_pagination&page={page}"
            
            try:
                response = self.session.get(url)
                response.raise_for_status()
                
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Tìm các link sản phẩm với nhiều selector
                selectors = [
                    'a[href*="/i/"]',
                    'a[data-testid="product-link"]',
                    '.ProductCard a',
                    '[data-testid="search-results"] a'
                ]
                
                page_products = []
                for selector in selectors:
                    elements = soup.select(selector)
                    for element in elements:
                        href = element.get('href')
                        if href and '/i/' in href and 'works/' not in href:
                            full_url = urljoin('https://www.redbubble.com', href)
                            if full_url not in product_links:
                                product_links.append(full_url)
                                page_products.append(full_url)
                
                print(f"Tìm thấy {len(page_products)} sản phẩm mới ở trang {page}")
                
                # Nếu không tìm thấy sản phẩm mới, dừng lại
                if not page_products:
                    print(f"Không có sản phẩm mới ở trang {page}, dừng cào.")
                    break
                    
            except Exception as e:
                print(f"Lỗi khi cào trang {page}: {e}")
                
            self.random_delay(4, 7)
            
        print(f"Tổng cộng tìm thấy {len(product_links)} sản phẩm")
        return product_links
    
    def scrape_product(self, product_url):
        """Cào thông tin chi tiết sản phẩm"""
        try:
            response = self.session.get(product_url)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Trích xuất dữ liệu từ JSON-LD hoặc script tags
            product_data = self.extract_json_data(soup)
            
            if not product_data:
                # Fallback: trích xuất từ HTML
                product_data = self.extract_html_data(soup)
            
            product_data['url'] = product_url
            return product_data
            
        except Exception as e:
            print(f"Lỗi khi cào {product_url}: {e}")
            return None
    
    def extract_json_data(self, soup):
        """Trích xuất dữ liệu từ JSON-LD script"""
        scripts = soup.find_all('script', type='application/ld+json')
        
        for script in scripts:
            try:
                data = json.loads(script.string)
                if isinstance(data, dict) and data.get('@type') == 'Product':
                    return {
                        'title': data.get('name', ''),
                        'description': data.get('description', ''),
                        'price': self.extract_price_from_json(data),
                        'images': self.extract_images_from_json(data),
                        'brand': data.get('brand', {}).get('name', 'Redbubble')
                    }
            except:
                continue
                
        return None
    
    def extract_html_data(self, soup):
        """Trích xuất dữ liệu từ HTML elements"""
        title = ''
        title_elem = soup.find('h1') or soup.find('[data-testid="product-title"]')
        if title_elem:
            title = title_elem.get_text().strip()
        
        description = ''
        desc_elem = soup.find('[data-testid="product-description"]') or soup.find('.product-description')
        if desc_elem:
            description = desc_elem.get_text().strip()
        
        # Tìm giá
        price = 0
        price_elem = soup.find('[data-testid="price"]') or soup.find('.price')
        if price_elem:
            price_text = price_elem.get_text()
            price_match = re.search(r'[\d,]+\.?\d*', price_text.replace(',', ''))
            if price_match:
                price = float(price_match.group())
        
        # Tìm hình ảnh
        images = []
        img_elements = soup.find_all('img')
        for img in img_elements:
            src = img.get('src') or img.get('data-src')
            if src and ('product' in src or 'image' in src):
                if src.startswith('//'):
                    src = 'https:' + src
                elif src.startswith('/'):
                    src = 'https://www.redbubble.com' + src
                images.append(src)
        
        return {
            'title': title,
            'description': description,
            'price': price,
            'images': images[:3],
            'brand': 'Redbubble'
        }
    
    def extract_price_from_json(self, data):
        """Trích xuất giá từ JSON data"""
        offers = data.get('offers', {})
        if isinstance(offers, list):
            offers = offers[0] if offers else {}
        
        price = offers.get('price', 0)
        return float(price) if price else 0
    
    def extract_images_from_json(self, data):
        """Trích xuất hình ảnh từ JSON data"""
        images = []
        
        # Từ image field
        image_data = data.get('image', [])
        if isinstance(image_data, str):
            images.append(image_data)
        elif isinstance(image_data, list):
            images.extend(image_data)
        
        return images[:3]
    
    def create_csv_row(self, product, index=0):
        """Tạo dòng CSV từ dữ liệu sản phẩm"""
        if not product:
            return None
            
        handle = re.sub(r'[^a-zA-Z0-9-]', '-', product['title'].lower()).strip('-')
        
        return {
            'Handle': handle,
            'Title': product['title'],
            'Body (HTML)': f'<p>{product["description"]}</p>',
            'Vendor': product.get('brand', 'Redbubble'),
            'Product Category': 'Apparel & Accessories > Clothing > Shirts & Tops',
            'Type': 'T-Shirt',
            'Tags': 'Redbubble, T-Shirt, Graphic Tee',
            'Published': 'TRUE',
            'Option1 Name': 'Size',
            'Option1 Value': 'M',
            'Option2 Name': '',
            'Option2 Value': '',
            'Option3 Name': '',
            'Option3 Value': '',
            'Variant SKU': f"{handle}-001",
            'Variant Grams': '150',
            'Variant Inventory Tracker': 'shopify',
            'Variant Inventory Qty': '100',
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
    
    def scrape_to_csv(self, base_url, output_file='redbubble_tshirts.csv', max_pages=5):
        """Cào dữ liệu và xuất CSV"""
        print("Bắt đầu cào dữ liệu Redbubble...")
        
        # Lấy danh sách sản phẩm
        product_links = self.get_product_links(base_url, max_pages)
        print(f"Tìm thấy {len(product_links)} sản phẩm")
        
        # Headers CSV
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
                print(f"Cào sản phẩm {i}/{len(product_links)}: {url}")
                
                product = self.scrape_product(url)
                if product:
                    row = self.create_csv_row(product, i)
                    if row:
                        writer.writerow(row)
                
                # Delay ngẫu nhiên để tránh bị chặn
                self.random_delay(4, 8)
        
        print(f"Hoàn thành! Dữ liệu đã lưu vào {output_file}")

# Sử dụng
if __name__ == "__main__":
    scraper = RedbubbleScraper()
    scraper.scrape_to_csv(
        "https://www.redbubble.com/shop/mens-clothing",
        "redbubble_mens_tshirts.csv",
        max_pages=2  # Cào 2 trang đầu
    )
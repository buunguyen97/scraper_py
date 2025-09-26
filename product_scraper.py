import requests
from bs4 import BeautifulSoup
import csv
import re
from urllib.parse import urljoin, urlparse
import time

class ProductScraper:
    def __init__(self, base_url):
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
        
    def scrape_product(self, product_url):
        """Cào thông tin sản phẩm từ URL"""
        try:
            response = self.session.get(product_url)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Trích xuất thông tin cơ bản
            title = self.extract_title(soup)
            description = self.extract_description(soup)
            price = self.extract_price(soup)
            images = self.extract_images(soup, product_url)
            variants = self.extract_variants(soup)
            
            return {
                'title': title,
                'description': description,
                'price': price,
                'images': images,
                'variants': variants,
                'url': product_url
            }
        except Exception as e:
            print(f"Lỗi khi cào {product_url}: {e}")
            return None
    
    def extract_title(self, soup):
        """Trích xuất tiêu đề sản phẩm"""
        selectors = ['h1', '.product-title', '.product-name', 'title']
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                return element.get_text().strip()
        return "Unknown Product"
    
    def extract_description(self, soup):
        """Trích xuất mô tả sản phẩm"""
        selectors = ['.product-description', '.description', '.product-details', 'meta[name="description"]']
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                if element.name == 'meta':
                    return element.get('content', '').strip()
                return element.get_text().strip()
        return ""
    
    def extract_price(self, soup):
        """Trích xuất giá sản phẩm"""
        selectors = ['.price', '.product-price', '.cost', '[data-price]']
        for selector in selectors:
            element = soup.select_one(selector)
            if element:
                price_text = element.get_text() if element.name != 'input' else element.get('value', '')
                price_match = re.search(r'[\d,]+\.?\d*', price_text.replace(',', ''))
                if price_match:
                    return float(price_match.group())
        return 0.0
    
    def extract_images(self, soup, base_url):
        """Trích xuất hình ảnh sản phẩm"""
        images = []
        selectors = ['.product-image img', '.gallery img', '.slider img', 'img[src*="product"]']
        
        for selector in selectors:
            for img in soup.select(selector):
                src = img.get('src') or img.get('data-src')
                if src:
                    full_url = urljoin(base_url, src)
                    if full_url not in images:
                        images.append(full_url)
        
        return images[:6]  # Giới hạn 6 ảnh
    
    def extract_variants(self, soup):
        """Trích xuất các biến thể sản phẩm"""
        variants = []
        
        # Tìm các option như size, color
        size_options = self.extract_options(soup, ['size', 'Size', 'SIZE'])
        color_options = self.extract_options(soup, ['color', 'Color', 'COLOR'])
        
        if not size_options and not color_options:
            return [{'option1': '', 'option2': '', 'option3': ''}]
        
        # Tạo tổ hợp variants
        if size_options and color_options:
            for color in color_options:
                for size in size_options:
                    variants.append({
                        'option1': color,
                        'option2': size,
                        'option3': ''
                    })
        elif size_options:
            for size in size_options:
                variants.append({
                    'option1': size,
                    'option2': '',
                    'option3': ''
                })
        elif color_options:
            for color in color_options:
                variants.append({
                    'option1': color,
                    'option2': '',
                    'option3': ''
                })
        
        return variants or [{'option1': '', 'option2': '', 'option3': ''}]
    
    def extract_options(self, soup, option_names):
        """Trích xuất các tùy chọn sản phẩm"""
        options = []
        
        for name in option_names:
            # Tìm select dropdown
            select = soup.find('select', {'name': re.compile(name, re.I)})
            if select:
                options.extend([opt.get_text().strip() for opt in select.find_all('option') if opt.get('value')])
            
            # Tìm radio buttons hoặc checkboxes
            inputs = soup.find_all('input', {'name': re.compile(name, re.I)})
            for inp in inputs:
                value = inp.get('value')
                if value:
                    options.append(value)
            
            # Tìm data attributes
            elements = soup.find_all(attrs={'data-' + name.lower(): True})
            for elem in elements:
                value = elem.get('data-' + name.lower())
                if value:
                    options.append(value)
        
        return list(set(options))  # Loại bỏ trùng lặp
    
    def create_csv_row(self, product, variant_index=0, variant=None):
        """Tạo một dòng CSV từ dữ liệu sản phẩm"""
        if not variant:
            variant = {'option1': '', 'option2': '', 'option3': ''}
        
        handle = re.sub(r'[^a-zA-Z0-9-]', '-', product['title'].lower()).strip('-')
        
        # Chỉ điền thông tin đầy đủ cho variant đầu tiên
        if variant_index == 0:
            return {
                'Handle': handle,
                'Title': product['title'],
                'Body (HTML)': f'<p>{product["description"]}</p>',
                'Vendor': 'Scraped Store',
                'Product Category': 'General',
                'Type': 'Product',
                'Tags': 'Scraped',
                'Published': 'TRUE',
                'Option1 Name': 'Color' if variant['option1'] else '',
                'Option1 Value': variant['option1'],
                'Option2 Name': 'Size' if variant['option2'] else '',
                'Option2 Value': variant['option2'],
                'Option3 Name': '',
                'Option3 Value': variant['option3'],
                'Variant SKU': f"{handle}-{variant_index+1}",
                'Variant Grams': '100',
                'Variant Inventory Tracker': 'shopify',
                'Variant Inventory Qty': '10',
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
        else:
            # Các variant khác chỉ cần thông tin cơ bản
            return {
                'Handle': handle,
                'Option1 Value': variant['option1'],
                'Option2 Value': variant['option2'],
                'Option3 Value': variant['option3'],
                'Variant SKU': f"{handle}-{variant_index+1}",
                'Variant Grams': '100',
                'Variant Inventory Tracker': 'shopify',
                'Variant Inventory Qty': '10',
                'Variant Inventory Policy': 'deny',
                'Variant Fulfillment Service': 'manual',
                'Variant Price': str(product['price']),
                'Variant Requires Shipping': 'TRUE',
                'Variant Taxable': 'TRUE',
                'Image Src': product['images'][min(variant_index, len(product['images'])-1)] if product['images'] else '',
                'Image Position': str(variant_index + 1)
            }
    
    def scrape_to_csv(self, product_urls, output_file='scraped_products.csv'):
        """Cào danh sách sản phẩm và xuất ra CSV"""
        # Đọc header từ file template
        template_headers = [
            'Handle', 'Title', 'Body (HTML)', 'Vendor', 'Product Category', 'Type', 'Tags', 'Published',
            'Option1 Name', 'Option1 Value', 'Option2 Name', 'Option2 Value', 'Option3 Name', 'Option3 Value',
            'Variant SKU', 'Variant Grams', 'Variant Inventory Tracker', 'Variant Inventory Qty',
            'Variant Inventory Policy', 'Variant Fulfillment Service', 'Variant Price', 'Variant Compare At Price',
            'Variant Requires Shipping', 'Variant Taxable', 'Variant Barcode', 'Image Src', 'Image Position',
            'Image Alt Text', 'Gift Card', 'SEO Title', 'SEO Description', 'Status'
        ]
        
        with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=template_headers)
            writer.writeheader()
            
            for url in product_urls:
                print(f"Đang cào: {url}")
                product = self.scrape_product(url)
                
                if product:
                    variants = product['variants']
                    for i, variant in enumerate(variants):
                        row = self.create_csv_row(product, i, variant)
                        writer.writerow(row)
                
                time.sleep(1)  # Tránh spam server
        
        print(f"Hoàn thành! Dữ liệu đã được lưu vào {output_file}")

# Sử dụng
if __name__ == "__main__":
    # Ví dụ sử dụng
    scraper = ProductScraper("https://example-store.com")
    
    # Danh sách URL sản phẩm cần cào
    product_urls = [
        "https://example-store.com/product1",
        "https://example-store.com/product2",
        # Thêm các URL khác...
    ]
    
    # Cào và xuất CSV
    scraper.scrape_to_csv(product_urls, "scraped_products.csv")
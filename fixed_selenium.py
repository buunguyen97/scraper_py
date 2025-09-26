from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
import csv
import time
import random

class FixedSeleniumScraper:
    def __init__(self):
        self.driver = self.setup_driver()
        
    def setup_driver(self):
        options = Options()
        # Tắt các log lỗi không cần thiết
        options.add_argument('--disable-logging')
        options.add_argument('--log-level=3')
        options.add_argument('--disable-extensions')
        options.add_argument('--disable-gpu')
        options.add_argument('--no-sandbox')
        options.add_argument('--disable-dev-shm-usage')
        options.add_argument('--disable-web-security')
        options.add_argument('--disable-features=VizDisplayCompositor')
        
        # Tắt Google services
        options.add_argument('--disable-background-networking')
        options.add_argument('--disable-sync')
        options.add_argument('--disable-translate')
        options.add_argument('--disable-ipc-flooding-protection')
        
        options.add_experimental_option('excludeSwitches', ['enable-logging'])
        options.add_experimental_option('useAutomationExtension', False)
        
        driver = webdriver.Chrome(options=options)
        return driver
    
    def scrape_simple(self, url):
        try:
            self.driver.get(url)
            time.sleep(3)
            
            # Tìm sản phẩm
            products = []
            links = self.driver.find_elements(By.CSS_SELECTOR, 'a[href*="/product"]')
            
            for link in links[:5]:  # Chỉ lấy 5 sản phẩm đầu
                href = link.get_attribute('href')
                text = link.text.strip()
                if href and text:
                    products.append({'title': text, 'url': href})
            
            return products
            
        except Exception as e:
            print(f"Error: {e}")
            return []
        finally:
            self.driver.quit()

if __name__ == "__main__":
    scraper = FixedSeleniumScraper()
    products = scraper.scrape_simple("https://example.com")
    print(f"Found {len(products)} products")
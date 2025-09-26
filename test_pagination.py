from redbubble_scraper import RedbubbleScraper
import requests
from bs4 import BeautifulSoup

def test_pagination_urls():
    """Test các URL phân trang của Redbubble"""
    base_url = "https://www.redbubble.com/shop/mens-clothing"
    
    # Test các format URL khác nhau
    test_urls = [
        f"{base_url}?page=1",
        f"{base_url}?page=2", 
        f"{base_url}?ref=shop_search_pagination&page=2",
        f"{base_url}?sortOrder=relevant&page=2"
    ]
    
    scraper = RedbubbleScraper()
    
    for url in test_urls:
        print(f"\nTest URL: {url}")
        try:
            response = scraper.session.get(url)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Đếm số sản phẩm
            products = soup.select('a[href*="/i/"]')
            print(f"Tìm thấy {len(products)} sản phẩm")
            
            # Kiểm tra pagination
            pagination = soup.select('.pagination, [data-testid="pagination"], .page-numbers')
            print(f"Có pagination: {len(pagination) > 0}")
            
        except Exception as e:
            print(f"Lỗi: {e}")

def quick_scrape_test():
    """Test nhanh cào 1 trang"""
    scraper = RedbubbleScraper()
    scraper.scrape_to_csv(
        "https://www.redbubble.com/shop/mens-clothing",
        "test_pagination.csv",
        max_pages=2
    )

if __name__ == "__main__":
    print("=== TEST PAGINATION ===")
    test_pagination_urls()
    
    print("\n=== TEST SCRAPE ===")
    quick_scrape_test()
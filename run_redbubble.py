from redbubble_scraper import RedbubbleScraper
from redbubble_selenium import RedbubbleSeleniumScraper

def run_basic_scraper():
    """Run basic scraper (faster)"""
    print("=== RUNNING BASIC SCRAPER ===")
    scraper = RedbubbleScraper()
    scraper.scrape_to_csv(
        "https://www.redbubble.com/shop/mens-clothing",
        "redbubble_basic.csv",
        max_pages=3
    )

def run_selenium_scraper():
    """Run Selenium scraper (slower but more stable)"""
    print("=== RUNNING SELENIUM SCRAPER ===")
    scraper = RedbubbleSeleniumScraper()
    scraper.scrape_to_csv(
        "https://www.redbubble.com/shop/mens-clothing",
        "redbubble_selenium.csv",
        max_pages=2
    )

if __name__ == "__main__":
    choice = input("Choose scraper (1=Basic, 2=Selenium): ")
    
    if choice == "1":
        run_basic_scraper()
    elif choice == "2":
        run_selenium_scraper()
    else:
        print("Running basic scraper...")
        run_basic_scraper()
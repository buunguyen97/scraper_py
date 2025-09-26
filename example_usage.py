from product_scraper import ProductScraper

# Khởi tạo scraper
scraper = ProductScraper("https://your-target-website.com")

# Danh sách URL sản phẩm cần cào
product_urls = [
    "https://your-target-website.com/product/shirt-1",
    "https://your-target-website.com/product/pants-1", 
    "https://your-target-website.com/product/hat-1",
    # Thêm URL sản phẩm khác...
]

# Cào dữ liệu và xuất CSV
scraper.scrape_to_csv(product_urls, "my_products.csv")

print("Cào dữ liệu hoàn tất!")
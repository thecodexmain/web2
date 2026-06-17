import http.server
import socketserver
import re
import urllib.parse
import json
import os
import requests
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor

PORT = int(os.environ.get("PORT", 8000))

def get_fallback_catalog():
    return [
        {
            "id": 1,
            "title": "Prestige 5 Litres Svachh Nakshatra Plus Induction Base Inner Lid Hard Anodised Pressure Handi |Black",
            "images": [
                "https://m.media-amazon.com/images/I/713Kl1I0CyL._SL1500_.jpg",
                "https://m.media-amazon.com/images/I/61stfFZduNL._SL1000_.jpg",
                "https://m.media-amazon.com/images/I/61d5WlFUjUL._SL1000_.jpg"
            ],
            "original_price": 4155,
            "selling_price": 278,
            "discount": "",
            "specs": {
                "Brand": "Prestige",
                "Capacity": "5 litres",
                "Material": "HARD ANODISED ALUMINIUM",
                "Colour": "Black"
            },
            "about": [
                "India's First No-Mess Pressure Cooker",
                "Nakshatra Plus Hard Anodised Pressure Handi is designed to last longer"
            ]
        },
        {
            "id": 2,
            "title": "Crompton Hill Briz 1200 mm (48 inch) High Speed 3 Blade Ceiling Fan",
            "images": [
                "https://rukminim2.flixcart.com/image/612/612/xif0q/fan/v/s/w/hill-briz-basic-77-1-induction-ceiling-fan-1200-crompton-original-imahn2dhnzxzgrz7.jpeg?q=70",
                "https://rukminim2.flixcart.com/image/612/612/xif0q/fan/b/o/4/surebreeze-hillbriz-deco-52-1-ceiling-fan-1200-crompton-original-imah7hhwy5ezvnrx.jpeg?q=70",
                "https://rukminim2.flixcart.com/image/612/612/xif0q/fan/1/l/8/-original-imahchg9zfnkkweq.jpeg?q=70"
            ],
            "original_price": 17009,
            "selling_price": 399,
            "discount": "",
            "specs": {
                "Brand": "Crompton",
                "Model Name": "Hill Briz",
                "Sweep Size": "1200 mm",
                "Speed": "380 RPM"
            },
            "about": [
                "High-speed ceiling fan with 380 RPM speed",
                "Sturdy 100% copper motor for long-lasting performance"
            ]
        },
        {
            "id": 3,
            "title": "LG 28 L Convection Microwave Oven (MC2846SL, Silver)",
            "images": [
                "https://m.media-amazon.com/images/I/71qaGnOxACL._SX679_.jpg",
                "https://m.media-amazon.com/images/I/81pv6L-v-VL._SL1500_.jpg"
            ],
            "original_price": 4789,
            "selling_price": 378,
            "discount": "",
            "specs": {
                "Brand": "LG",
                "Capacity": "28 Litres",
                "Colour": "Silver"
            },
            "about": [
                "Convection: Can be used for baking along with grilling, reheating, defrosting and cooking"
            ]
        }
    ]

def is_valid_img_url(src):
    if not src:
        return False
    src_lower = src.lower()
    
    # Block data/base64 inline images
    if src_lower.startswith('data:') or 'base64' in src_lower or ';base64' in src_lower:
        return False
        
    # Block tracking, analytics, and pixels
    tracking_words = [
        'pixel', 'spacer', '1x1', 'blank.gif', 'doubleclick', 'google-analytics', 
        'facebook.com/tr', 'fbpx', 'hotjar', 'telemetry', 'analytics', 'click',
        'statcounter', 'track', 'beacon', 'tr?id='
    ]
    if any(tw in src_lower for tw in tracking_words):
        return False
        
    # Block payment, trust, badge, and non-product UI elements
    ui_and_trust_words = [
        'pay-latter', 'pay-later', 'gpay', 'paytm', 'phonepe', 'visa', 'mastercard', 
        'rupay', 'cod-icon', 'payment', 'secured', 'shield', 'trust', 'guarantee', 
        'badge', 'delivery', 'shipping', 'card', 'checkout', 'upi', 'razorpay',
        'ssl', 'norton', 'mcafee', 'logo', 'icon', 'arrow', 'banner', 'hero-bg'
    ]
    if any(uw in src_lower for uw in ui_and_trust_words):
        return False
        
    return True

def scrape_url(target_url):
    if not target_url.startswith('http'):
        target_url = 'http://' + target_url
    
    parsed = urllib.parse.urlparse(target_url)
    base_url = f"{parsed.scheme}://{parsed.netloc}"
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/115.0.0.0 Safari/537.36"
    }
    
    # 1. Try to fetch products.json directly first
    json_url = f"{base_url}/products.json"
    try:
        print(f"[Scraper] Trying direct JSON fetch: {json_url}")
        r = requests.get(json_url, headers=headers, timeout=5)
        if r.status_code == 200:
            data = r.json()
            if isinstance(data, list) and len(data) > 0 and 'title' in data[0]:
                print(f"[Scraper] Successfully extracted {len(data)} products from products.json")
                return data
    except Exception as e:
        print(f"[Scraper] JSON extract failed: {e}")

    # 2. Check if this is a single product detail page
    is_single = any(x in target_url.lower() for x in ['/dp/', '/gp/', '/product/', '/product-details/', '/p/'])
    if is_single:
        try:
            print(f"[Scraper] Detected single product page: {target_url}")
            r = requests.get(target_url, headers=headers, timeout=10)
            if r.status_code == 200:
                soup = BeautifulSoup(r.text, 'html.parser')
                
                # Title
                title = ""
                title_el = soup.find('h1') or soup.find(id='productTitle') or soup.find(class_=re.compile(r'product-title|title|name'))
                if title_el:
                    title = title_el.get_text().strip()
                
                # Price
                price = 299
                price_el = soup.find(class_=re.compile(r'price-whole|price-amount|selling-price|price')) or soup.find(id='priceblock_ourprice') or soup.find(class_='a-price-whole')
                if price_el:
                    price_text = re.sub(r'[^\d]', '', price_el.get_text())
                    if price_text:
                        price = int(price_text)
                
                # Extract image list (slideshow)
                images = []
                
                # Amazon altImages or standard thumbnail galleries
                img_containers = soup.find_all(class_=re.compile(r'altImages|imageBlock|thumbs|gallery|carousel|slider|swiper'))
                for c in img_containers:
                    for img in c.find_all('img'):
                        src = img.get('src') or img.get('data-src') or img.get('data-a-dynamic-image')
                        if src and is_valid_img_url(src):
                            images.append(src)
                
                # Amazon script blocks containing image arrays
                for script in soup.find_all('script'):
                    content = script.string
                    if content and ('initial' in content or 'ImageBlock' in content):
                        matches = re.findall(r'https://images-na\.ssl-images-amazon\.com/images/I/[A-Za-z0-9_\-\.]+\.jpg', content)
                        for m in matches:
                            if is_valid_img_url(m) and m not in images:
                                images.append(m)
                        matches_m = re.findall(r'https://m\.media-amazon\.com/images/I/[A-Za-z0-9_\-\.]+\.jpg', content)
                        for m in matches_m:
                            if is_valid_img_url(m) and m not in images:
                                images.append(m)

                # Fallback to landing image
                main_img_el = soup.find(id='landingImage') or soup.find(class_=re.compile(r'main-image|featured-image|landing-image'))
                if main_img_el:
                    src = main_img_el.get('src') or main_img_el.get('data-src')
                    if src and is_valid_img_url(src):
                        images.insert(0, src)
                
                # Clean up URLs (deduplicate and filter thumbnails to high-res versions)
                clean_imgs = []
                for src in images:
                    if not is_valid_img_url(src):
                        continue
                    if "images-amazon.com" in src or "media-amazon.com" in src:
                        src = re.sub(r'\._[A-Z0-9]+_\.', '.', src)
                    
                    if src.startswith('/'):
                        src = base_url + src
                    elif not src.startswith('http'):
                        src = f"{base_url}/{src.lstrip('/')}"
                    
                    if src not in clean_imgs and len(clean_imgs) < 8:
                        clean_imgs.append(src)
                
                if title and len(clean_imgs) > 0:
                    return [{
                        "id": 1,
                        "title": title,
                        "images": clean_imgs,
                        "original_price": price * 10,
                        "selling_price": price,
                        "discount": "",
                        "specs": {},
                        "about": []
                    }]
        except Exception as e:
            print(f"[Scraper] Single product scraping failed: {e}")
        
    # 3. Try scraping HTML product cards
    try:
        print(f"[Scraper] Fetching HTML listing from {target_url}")
        r = requests.get(target_url, headers=headers, timeout=10)
        if r.status_code != 200:
            raise Exception(f"HTTP {r.status_code}")
            
        soup = BeautifulSoup(r.text, 'html.parser')
        products = []
        
        # Look for cards
        cards = soup.find_all(class_=re.compile(r'product-card|product_card|card|item|prod'))
        if not cards:
            cards = [a for a in soup.find_all('a') if a.find('img')]
            
        for idx, card in enumerate(cards):
            title_el = card.find(class_=re.compile(r'title|name|header')) or card.find('div', style=re.compile(r'font-weight')) or card.find('h3') or card.find('p')
            img_el = card.find('img')
            price_el = card.find(class_=re.compile(r'price|selling|price-row')) or card.find('b') or card.find('span')
            
            # Find detail link href if any
            detail_link = None
            if card.name == 'a' and card.get('href'):
                detail_link = card.get('href')
            else:
                a_el = card.find('a')
                if a_el and a_el.get('href'):
                    detail_link = a_el.get('href')
            
            if title_el and img_el:
                title = title_el.get_text().strip()
                if len(title) < 5:
                    continue
                img_src = img_el.get('src') or img_el.get('data-src')
                if img_src and not is_valid_img_url(img_src):
                    img_src = None
                
                if img_src:
                    if img_src.startswith('/'):
                        img_src = base_url + img_src
                    elif not img_src.startswith('http'):
                        img_src = f"{base_url}/{img_src.lstrip('/')}"
                    
                price = 299
                if price_el:
                    price_text = re.sub(r'[^\d]', '', price_el.get_text())
                    if price_text:
                        price = int(price_text)
                
                products.append({
                    "id": len(products) + 1,
                    "title": title,
                    "images": [img_src] if img_src else [],
                    "original_price": price * 10,
                    "selling_price": price,
                    "discount": "",
                    "specs": {},
                    "about": [],
                    "_detail_link": detail_link
                })
        
        # Parallel fetch details pages for slideshow images
        if len(products) > 0:
            print(f"[Scraper] Extracted {len(products)} listing cards. Enriching with slideshow images...")
            
            # Limit parallel fetching to top 16 products to prevent rate limits / slowness
            enrich_list = products[:16]
            
            def fetch_detail_images(prod):
                detail_href = prod.get('_detail_link')
                if not detail_href:
                    return prod
                
                # Resolve full URL
                detail_url = urllib.parse.urljoin(target_url, detail_href)
                try:
                    res = requests.get(detail_url, headers=headers, timeout=3)
                    if res.status_code == 200:
                        detail_soup = BeautifulSoup(res.text, 'html.parser')
                        detail_imgs = []
                        
                        # Check sliders/carousels/thumbs
                        slider_containers = detail_soup.find_all(class_=re.compile(r'carousel|slide|gallery|photo|thumb|swiper|detail-img'))
                        for container in slider_containers:
                            for img in container.find_all('img'):
                                src = img.get('src') or img.get('data-src') or img.get('data-lazy')
                                if src and is_valid_img_url(src):
                                    detail_imgs.append(src)
                        
                        # Fallback: get any non-logo/non-icon images
                        if not detail_imgs:
                            for img in detail_soup.find_all('img'):
                                src = img.get('src') or img.get('data-src')
                                if src and is_valid_img_url(src):
                                    if not any(x in src.lower() for x in ['logo', 'icon', 'badge', 'banner', 'trust', 'secure']):
                                        detail_imgs.append(src)
                        
                        # Clean and deduplicate URLs
                        clean_imgs = []
                        # Put primary image first
                        if prod['images']:
                            clean_imgs.extend(prod['images'])
                            
                        for src in detail_imgs:
                            if not is_valid_img_url(src):
                                continue
                            if src.startswith('/'):
                                src = base_url + src
                            elif not src.startswith('http'):
                                src = f"{base_url}/{src.lstrip('/')}"
                            
                            if src not in clean_imgs and len(clean_imgs) < 6:
                                clean_imgs.append(src)
                        
                        if len(clean_imgs) > 0:
                            prod['images'] = clean_imgs
                except Exception as e:
                    print(f"[Scraper] Failed to fetch subpage detail images from {detail_url}: {e}")
                return prod
            
            with ThreadPoolExecutor(max_workers=8) as executor:
                enriched_products = list(executor.map(fetch_detail_images, enrich_list))
                
            # Combine back
            products = enriched_products + products[16:]
            
            # Clean temporary helper keys
            for prod in products:
                prod.pop('_detail_link', None)
                
            print(f"[Scraper] Scraped {len(products)} products from HTML DOM with slideshow image enrichment.")
            return products
            
    except Exception as e:
        print(f"[Scraper] HTML DOM scraping failed: {e}")
        
    # 4. Fallback
    print("[Scraper] Falling back to standard catalog...")
    return get_fallback_catalog()


class CustomRouter(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        query = parsed_url.query
        
        # Route: /product-details/:id -> /product_details.html?id=:id
        if path.startswith('/product-details/'):
            m = re.match(r'^/product-details/(\d+)', path)
            if m:
                prod_id = m.group(1)
                new_query = f"id={prod_id}"
                if query:
                    new_query += f"&{query}"
                self.path = f"/product_details.html?{new_query}"
                print(f"[Route] Redirected {path} to {self.path}")
                
        # Route: /payment/:prices -> /payment.html?prices=:prices
        elif path.startswith('/payment/'):
            m = re.match(r'^/payment/([\d\.]+)', path)
            if m:
                prices = m.group(1)
                new_query = f"prices={prices}"
                if query:
                    new_query += f"&{query}"
                self.path = f"/payment.html?{new_query}"
                print(f"[Route] Redirected {path} to {self.path}")
                
        # Route: /address -> /address.html
        elif path == '/address' or path == '/address/':
            new_query = query
            self.path = f"/address.html"
            if new_query:
                self.path += f"?{new_query}"
            print(f"[Route] Redirected {path} to {self.path}")
            
        # Route: /ordersummdary -> /ordersummdary.html
        elif path == '/ordersummdary' or path == '/ordersummdary/':
            new_query = query
            self.path = f"/ordersummdary.html"
            if new_query:
                self.path += f"?{new_query}"
            print(f"[Route] Redirected {path} to {self.path}")
            
        # Route: /admin -> /admin.html
        elif path == '/admin' or path == '/admin/':
            new_query = query
            self.path = f"/admin.html"
            if new_query:
                self.path += f"?{new_query}"
            print(f"[Route] Redirected {path} to {self.path}")
            
        # API Route: GET /api/config -> Return config.json
        if path == '/api/config':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            if os.path.exists('config.json'):
                with open('config.json', 'r', encoding='utf-8') as f:
                    self.wfile.write(f.read().encode('utf-8'))
            else:
                self.wfile.write(b'{"upi_id": "merchant@ybl"}')
            return

        # API Route: GET /api/orders -> Return orders.json
        elif path == '/api/orders':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            if os.path.exists('orders.json'):
                with open('orders.json', 'r', encoding='utf-8') as f:
                    self.wfile.write(f.read().encode('utf-8'))
            else:
                self.wfile.write(b'[]')
            return

        return super().do_GET()

    def do_POST(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path
        
        # Helper to read request body
        content_length = int(self.headers.get('Content-Length', 0))
        post_data = self.rfile.read(content_length) if content_length > 0 else b''
        
        # Endpoint: POST /save-products -> Save evaluated products array
        if path == '/save-products':
            try:
                products_list = json.loads(post_data.decode('utf-8'))
                with open('products.json', 'w', encoding='utf-8') as f:
                    json.dump(products_list, f, indent=2, ensure_ascii=False)
                
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(b'{"status": "success", "message": "products.json saved"}')
                print("[API] Saved products.json successfully")
            except Exception as e:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(f'{{"status": "error", "message": "{str(e)}"}}'.encode('utf-8'))
                print(f"[API] Error saving products: {e}")
            return
            
        # Endpoint: POST /log -> Save client log for debugging
        elif path == '/log':
            try:
                log_text = post_data.decode('utf-8')
                with open('client_logs.txt', 'a', encoding='utf-8') as f:
                    f.write(log_text + '\n')
                self.send_response(200)
                self.end_headers()
            except Exception as e:
                self.send_response(400)
                self.end_headers()
            return

        # Endpoint: POST /api/config -> Update UPI ID
        elif path == '/api/config':
            try:
                config_data = json.loads(post_data.decode('utf-8'))
                with open('config.json', 'w', encoding='utf-8') as f:
                    json.dump(config_data, f, indent=2, ensure_ascii=False)
                
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(b'{"status": "success", "message": "config.json updated"}')
                print("[API] Updated config.json successfully")
            except Exception as e:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(f'{{"status": "error", "message": "{str(e)}"}}'.encode('utf-8'))
            return

        # Endpoint: POST /api/orders -> Append or overwrite orders
        elif path == '/api/orders':
            try:
                payload = json.loads(post_data.decode('utf-8'))
                
                orders = []
                if isinstance(payload, list):
                    # Overwrite/Clear list
                    orders = payload
                else:
                    # Append single order
                    if os.path.exists('orders.json'):
                        try:
                            with open('orders.json', 'r', encoding='utf-8') as f:
                                orders = json.loads(f.read())
                        except:
                            pass
                    orders.append(payload)
                
                with open('orders.json', 'w', encoding='utf-8') as f:
                    json.dump(orders, f, indent=2, ensure_ascii=False)
                
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(b'{"status": "success", "message": "orders updated"}')
                print("[API] Orders list updated successfully")
            except Exception as e:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(f'{{"status": "error", "message": "{str(e)}"}}'.encode('utf-8'))
            return

        # Endpoint: POST /api/scrape -> Scrape products from a target URL
        elif path == '/api/scrape':
            try:
                payload = json.loads(post_data.decode('utf-8'))
                target_url = payload.get('url', '').strip()
                if not target_url:
                    raise Exception("Target URL is required")
                
                scraped_products = scrape_url(target_url)
                
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({
                    "status": "success",
                    "products": scraped_products
                }, ensure_ascii=False).encode('utf-8'))
                print(f"[API] Scraped {len(scraped_products)} products successfully")
            except Exception as e:
                self.send_response(400)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps({
                    "status": "error",
                    "message": str(e)
                }).encode('utf-8'))
                print(f"[API] Scrape error: {e}")
            return

        self.send_response(404)
        self.end_headers()

import os
import json

if __name__ == '__main__':
    socketserver.ThreadingTCPServer.allow_reuse_address = True
    with socketserver.ThreadingTCPServer(("", PORT), CustomRouter) as httpd:
        print(f"Server running at http://localhost:{PORT}/")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down server...")
            httpd.server_close()

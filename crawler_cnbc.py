import feedparser
import pymongo
import requests
from bs4 import BeautifulSoup
from datetime import datetime
import time
import sys

# === KONFIGURASI MONGODB ATLAS ===
MONGO_URI = "mongodb+srv://pawaslee_:Sayaganteng2_@basisdataawan.b0fuina.mongodb.net/?retryWrites=true&w=majority"
DB_NAME = "CNBC_UCP"
COL_NAME = "cnbc_BERITA"

def get_db_collection():
    try:
        client = pymongo.MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        client.admin.command('ping')
        return client[DB_NAME][COL_NAME]
    except Exception as e:
        print(f"\n[ERROR] Koneksi MongoDB Gagal: {e}")
        sys.exit(1)

def crawl_cnbc_rss():
    print(f"[{datetime.now()}] Memulai crawling CNBC Indonesia via RSS Feed...")
    
    # Menggunakan RSS Feed Resmi CNBC (Lebih stabil dan anti-blokir)
    rss_url = "https://www.cnbcindonesia.com/news/rss"
    
    try:
        feed = feedparser.parse(rss_url)
    except Exception as e:
        print(f"[ERROR] Gagal akses RSS: {e}")
        return

    print(f"Ditemukan {len(feed.entries)} berita terbaru di feed.")
    
    collection = get_db_collection()
    scraped_count = 0

    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/123.0.0.0 Safari/537.36'
    }

    for entry in feed.entries:
        url = entry.link
        
        # Filter Tema: Karena ini RSS umum, kita filter yang mengandung kata kunci lingkungan
        keywords = ['lingkungan', 'eco', 'green', 'sustainability', 'energi', 'karbon', 'iklim', 'hutan']
        is_relevant = any(kw in entry.title.lower() or kw in entry.summary.lower() for kw in keywords)
        
        if not is_relevant:
            continue

        # Hindari Duplikasi
        if collection.find_one({"url": url}):
            continue
            
        try:
            # Ambil isi berita lengkap dengan BeautifulSoup
            res = requests.get(url, headers=headers, timeout=10)
            soup = BeautifulSoup(res.text, 'html.parser')
            
            body_elem = soup.find('div', class_='detail_text')
            isi_berita = " ".join(body_elem.get_text().split()) if body_elem else entry.summary

            document = {
                "url": url,
                "judul": entry.title,
                "tanggal_publish": entry.published,
                "isi_berita": isi_berita,
                "scraped_at": datetime.now()
            }

            collection.insert_one(document)
            scraped_count += 1
            print(f"SUKSES [{scraped_count}]: {entry.title[:50]}...")
            
            time.sleep(1) # Etika scraping
            
        except Exception as e:
            print(f"Gagal mengambil detail: {url}")
            continue

    print(f"\n[{datetime.now()}] SELESAI! Berhasil menambah {scraped_count} data ke MongoDB.")

if __name__ == "__main__":
    crawl_cnbc_rss()
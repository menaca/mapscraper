# Google Maps Lead Scraper

Google Maps'tan diyetisyen (ve ileride diş hekimi, doktor vb.) işletmelerini çeken, web sitesi olmayan veya sadece sosyal medya linki olanları "uygun" olarak işaretleyen Playwright tabanlı lead generation sistemi.

## Kurulum

```bash
pip install -r requirements.txt
playwright install chromium
```

## Kullanım

```bash
# Tüm config ile çalıştır
python -m src.main

# Sadece belirli şehirler
python -m src.main --cities ankara izmir

# Sadece diyetisyen
python -m src.main --type diyetisyen

# Headless modda çalıştır (pencere açılmaz)
python -m src.main --headless
```

Çıktı: `output/leads_YYYY-MM-DD_HHMMSS.xlsx`

## Config

`config.yaml` dosyasında şehirler, iş grupları ve limitler tanımlanır.

## Excel Çıktısı

- **uygunlar**: Website yok veya sadece sosyal medya (Instagram, Facebook vb.) – web sitesi satışı hedefi
- **uygun_olmayanlar**: Kurumsal/kişisel web sitesi mevcut

## Riskler

- Google Maps CAPTCHA veya IP engeli verebilir. Yavaş hız ve `--headless` olmadan çalıştırma önerilir.
- Uzun vadede Outscraper gibi API servisleri daha güvenilir olabilir.

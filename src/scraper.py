"""
Google Maps Playwright scraper.
Arama, scroll, detay sayfası parse.
"""

import random
import re
import time
from typing import Any
from urllib.parse import urljoin, urlparse

from playwright.sync_api import Page, sync_playwright

from .classifier import classify_website


def _random_delay(min_sec: float, max_sec: float) -> None:
    """Rastgele bekleme - anti-bot."""
    time.sleep(random.uniform(min_sec, max_sec))


def _normalize_place_url(url: str, base: str = "https://www.google.com") -> str:
    """Place URL'ini tam formata getir."""
    if not url or "place" not in url.lower():
        return ""
    if url.startswith("/"):
        url = urljoin(base, url)
    # Sadece place kısmını al (data= parametreleriyle)
    parsed = urlparse(url)
    if "maps" in parsed.path or "place" in parsed.path:
        return url
    return ""


def _extract_place_urls(page: Page) -> list[str]:
    """Sayfadaki place linklerini topla."""
    urls = []
    try:
        # Place linkleri genelde bu pattern'da
        links = page.locator('a[href*="/maps/place/"], a[href*="google.com/maps/place/"]').all()
        seen = set()
        for link in links:
            try:
                href = link.get_attribute("href")
                if href and "place" in href:
                    full = _normalize_place_url(href)
                    if full and full not in seen:
                        seen.add(full)
                        urls.append(full)
            except Exception:
                continue
    except Exception:
        pass
    return urls


def _scroll_results_panel(page: Page, target_count: int, delay: tuple[float, float]) -> None:
    """Sonuç panelini scroll ederek daha fazla sonuç yükle."""
    prev_count = 0
    unchanged = 0
    max_unchanged = 3  # 3 scroll'da yeni sonuç yoksa dur

    while unchanged < max_unchanged:
        urls = _extract_place_urls(page)
        current = len(urls)
        if current >= target_count:
            break
        if current == prev_count:
            unchanged += 1
        else:
            unchanged = 0
        prev_count = current

        # Scrollable container - Google Maps side panel
        try:
            page.evaluate("""
                () => {
                    const scrollable = document.querySelector('div[role="feed"]');
                    if (scrollable) {
                        scrollable.scrollTop = scrollable.scrollHeight;
                    }
                }
            """)
        except Exception:
            pass
        _random_delay(*delay)


def _parse_place_detail(html: str, place_url: str) -> dict[str, Any]:
    """Place detay sayfasından veri çıkar (regex ile - parsel bağımlılığı yok)."""

    def _aria(label: str, strip_label: bool = True) -> str:
        # aria-label="...Label...value..." pattern
        escaped = re.escape(label)
        pattern = rf'aria-label="([^"]*{escaped}[^"]*)"'
        m = re.search(pattern, html, re.IGNORECASE)
        if not m:
            return ""
        val = m.group(1)
        if strip_label and label in val:
            return val.split(label, 1)[1].strip()
        return val.strip()

    # İsim - h1 içinden
    h1_match = re.search(r"<h1[^>]*>([^<]*(?:<[^>]+>[^<]*)*)</h1>", html, re.DOTALL | re.I)
    name = ""
    if h1_match:
        name = re.sub(r"<[^>]+>", "", h1_match.group(1)).strip()
    if not name:
        name = _aria("İşletme") or _aria("Business") or ""

    # Türkçe ve İngilizce label'lar
    address = _aria("Adres: ") or _aria("Address: ") or ""
    website = _aria("Web sitesi: ") or _aria("Website: ") or ""
    phone = _aria("Telefon: ") or _aria("Phone: ") or ""

    # Rating
    stars_text = _aria("yıldız") or _aria("stars") or ""
    stars_match = re.search(r"([\d,\.]+)", stars_text)
    stars = stars_match.group(1).replace(",", ".") if stars_match else ""

    reviews_text = _aria("yorum") or _aria("reviews") or ""
    reviews_match = re.search(r"[\d\.]+", reviews_text.replace(",", ""))
    reviews = reviews_match.group(0) if reviews_match else ""

    # Kategori - jsaction category button
    cat_match = re.search(
        r'<button[^>]*jsaction="[^"]*category[^"]*"[^>]*>([^<]+)</button>',
        html,
        re.I,
    )
    category = cat_match.group(1).strip() if cat_match else ""

    return {
        "isletme_adi": name,
        "adres": address,
        "telefon": phone,
        "website": website,
        "puan": stars,
        "yorum_sayisi": reviews,
        "kategori": category,
        "place_url": place_url,
    }


def scrape_search(
    query: str,
    city: str,
    limit: int,
    delay: tuple[float, float],
    headless: bool = True,
) -> list[dict[str, Any]]:
    """
    Tek bir arama (örn: diyetisyen ankara) için scraping yap.

    Returns:
        Sınıflandırılmış lead listesi (durum ve sebep eklenmiş)
    """
    search_query = f"{query} {city}"
    search_url = f"https://www.google.com/maps/search/{search_query.replace(' ', '+')}/?hl=tr"

    all_leads: list[dict[str, Any]] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(
            locale="tr-TR",
            extra_http_headers={"Accept-Language": "tr-TR,tr;q=0.9,en;q=0.8"},
        )
        page = context.new_page()

        try:
            page.goto(search_url, wait_until="domcontentloaded", timeout=30000)
            _random_delay(*delay)

            # Sonuçları yükle
            _scroll_results_panel(page, limit, delay)
            place_urls = _extract_place_urls(page)[:limit]

            for i, place_url in enumerate(place_urls):
                try:
                    page.goto(place_url, wait_until="domcontentloaded", timeout=15000)
                    _random_delay(*delay)

                    # Detay yüklensin
                    page.wait_for_selector("h1", timeout=10000)
                    _random_delay(0.5, 1)

                    html = page.content()
                    data = _parse_place_detail(html, place_url)
                    data["sehir"] = city

                    durum, sebep = classify_website(data.get("website"))
                    data["durum"] = durum
                    data["sebep"] = sebep

                    all_leads.append(data)

                except Exception as e:
                    # Hata olsa da devam et
                    all_leads.append({
                        "isletme_adi": "",
                        "adres": "",
                        "telefon": "",
                        "website": "",
                        "puan": "",
                        "yorum_sayisi": "",
                        "kategori": "",
                        "place_url": place_url,
                        "sehir": city,
                        "durum": "HATA",
                        "sebep": str(e),
                    })

        finally:
            browser.close()

    return all_leads

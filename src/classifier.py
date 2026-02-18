"""
Website vs sosyal medya URL sınıflandırması.
Boş/sosyal medya = UYGUN (web sitesi satışı hedefi)
Kişisel/kurumsal site = UYGUN DEĞİL
"""

from urllib.parse import urlparse
from typing import Tuple

# Sosyal medya domainleri - bunlara sahip işletmeler UYGUN sayılır
SOCIAL_MEDIA_DOMAINS = {
    "instagram.com",
    "www.instagram.com",
    "facebook.com",
    "www.facebook.com",
    "fb.com",
    "www.fb.com",
    "twitter.com",
    "www.twitter.com",
    "x.com",
    "www.x.com",
    "linkedin.com",
    "www.linkedin.com",
    "youtube.com",
    "www.youtube.com",
    "tiktok.com",
    "www.tiktok.com",
    "wa.me",
    "api.whatsapp.com",
    "whatsapp.com",
    "web.whatsapp.com",
}


def _normalize_url(url: str) -> str:
    """URL'i temizle ve lowercase yap."""
    if not url or not isinstance(url, str):
        return ""
    url = url.strip().lower()
    if not url.startswith(("http://", "https://")):
        url = "https://" + url
    return url


def _extract_domain(url: str) -> str:
    """URL'den domain çıkar."""
    try:
        parsed = urlparse(_normalize_url(url))
        netloc = parsed.netloc or ""
        # www. prefix'i kaldır
        if netloc.startswith("www."):
            netloc = netloc[4:]
        return netloc
    except Exception:
        return ""


def classify_website(website: str | None) -> Tuple[str, str]:
    """
    Website URL'ini sınıflandır.

    Returns:
        Tuple[durum, sebep]
        durum: "UYGUN" veya "UYGUN DEĞİL"
        sebep: Açıklama
    """
    if not website or not str(website).strip():
        return "UYGUN", "Website yok"

    domain = _extract_domain(website)
    if not domain:
        return "UYGUN", "Website yok"

    # Sosyal medya mı kontrol et
    if domain in SOCIAL_MEDIA_DOMAINS:
        return "UYGUN", "Sadece sosyal medya"

    # Alt domain kontrolü (örn: tr.linkedin.com)
    for social in SOCIAL_MEDIA_DOMAINS:
        base = social.replace("www.", "")
        if domain.endswith("." + base) or domain == base:
            return "UYGUN", "Sadece sosyal medya"

    return "UYGUN DEĞİL", "Web sitesi mevcut"

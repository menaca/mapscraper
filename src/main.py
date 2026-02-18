"""
CLI - Config yükle, scrape çalıştır, Excel export.
"""

import argparse
from datetime import datetime
from pathlib import Path

import yaml

from .exporter import to_excel
from .scraper import scrape_search


def load_config(config_path: str | Path) -> dict:
    """config.yaml yükle."""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Config bulunamadı: {path}")
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def main() -> None:
    parser = argparse.ArgumentParser(description="Google Maps Lead Scraper")
    parser.add_argument("--config", default="config.yaml", help="Config dosyası yolu")
    parser.add_argument("--cities", nargs="*", help="Sadece bu şehirler (boşsa config'tekiler)")
    parser.add_argument("--type", dest="business_type", help="Sadece bu iş grubu (örn: diyetisyen)")
    parser.add_argument("--headless", action="store_true", default=False, help="Headless modda çalıştır (pencere açılmaz)")
    args = parser.parse_args()

    config = load_config(args.config)
    cities = args.cities if args.cities else config.get("cities", [])
    limits = config.get("limits", {})
    limit = limits.get("results_per_city", 50)
    delay = (
        limits.get("delay_min_sec", 2),
        limits.get("delay_max_sec", 5),
    )

    business_types = config.get("business_types", [])
    if args.business_type:
        business_types = [bt for bt in business_types if bt.get("id") == args.business_type]
        if not business_types:
            print(f"İş grubu bulunamadı: {args.business_type}")
            return

    all_leads: list[dict] = []

    for bt in business_types:
        query = bt.get("query", bt.get("id", ""))
        bt_id = bt.get("id", "unknown")
        print(f"\nİş grubu: {bt_id} (query: {query})")

        for city in cities:
            print(f"  Şehir: {city}...")
            leads = scrape_search(
                query=query,
                city=city,
                limit=limit,
                delay=delay,
                headless=args.headless,
            )
            all_leads.extend(leads)
            print(f"    {len(leads)} kayıt")

    output_dir = Path("output")
    timestamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    output_path = output_dir / f"leads_{timestamp}.xlsx"

    to_excel(all_leads, output_path)
    print(f"\nExcel kaydedildi: {output_path}")
    uygun = sum(1 for l in all_leads if l.get("durum") == "UYGUN")
    uygun_degil = sum(1 for l in all_leads if l.get("durum") == "UYGUN DEĞİL")
    print(f"Özet: Uygun={uygun}, Uygun Değil={uygun_degil}, Toplam={len(all_leads)}")


if __name__ == "__main__":
    main()

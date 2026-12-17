"""Source catalog and download cache for the five completed NBA seasons."""

import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import Request, urlopen

from bs4 import BeautifulSoup

from part_2 import ROOT

YEARS = range(2022, 2027)
CAPS = dict(zip(YEARS, [112_414_000, 123_655_000, 136_021_000, 140_588_000, 154_647_000]))
RAW = ROOT / "data/raw/phase1"
OUTPUT = ROOT / "data/output/phase1"
NBA = ("https://raw.githubusercontent.com/sportsdataverse/hoopR-nba-stats-data/"
       "33358e35e1013b6165d5f779f337575704602506/nba_stats/leaguedash/parquet")
KAGGLE = "https://www.kaggle.com/api/v1/datasets/download"
SOURCES = {
    "history.zip": f"{KAGGLE}/sumitrodatta/nba-aba-baa-stats?datasetVersionNumber=58",
    "payroll_2022.html": "https://boardroom.tv/nba-team-salaries-2022/",
}
ESPN_YEARS = (2022, 2023, 2024, 2026)
for year in YEARS:
    SOURCES[f"nba_players_{year}.parquet"] = f"{NBA}/player_stats_base_{year}.parquet"
    SOURCES[f"nba_teams_{year}.parquet"] = f"{NBA}/team_stats_advanced_{year}.parquet"
    if year > 2022:
        SOURCES[f"payroll_{year}.html"] = f"https://www.salaryswish.com/past-team-payrolls/{year}"


def espn_url(year, page):
    return f"https://www.espn.com/nba/salaries/_/year/{year}/page/{page}"


def download(path, url):
    if path.exists():
        return
    for attempt in range(3):
        try:
            request = Request(url, headers={"User-Agent": "ProjectSDV/1.0"})
            with urlopen(request, timeout=45) as response:
                content = response.read()
            temp = path.with_suffix(path.suffix + ".partial")
            temp.write_bytes(content)
            temp.replace(path)
            return
        except OSError:
            if attempt == 2:
                raise


def espn_pages(raw, year, retrieve=False):
    for page in range(1, 26):
        path = raw / f"espn_salary_{year}_{page}.html"
        url = espn_url(year, page)
        if retrieve:
            download(path, url)
        soup = BeautifulSoup(path.read_bytes(), "html.parser")
        table = soup.find("table", class_="tablehead")
        if table is None:
            raise ValueError(f"No ESPN salary table: {url}")
        yield path, url, table
        next_page = f"/nba/salaries/_/year/{year}/page/{page + 1}"
        if not soup.select_one(f'a[href$="{next_page}"]'):
            return
    raise ValueError(f"Unterminated ESPN pagination for {year}")


def fetch(raw: Path):
    raw.mkdir(parents=True, exist_ok=True)

    with ThreadPoolExecutor(max_workers=5) as pool:
        tasks = [pool.submit(download, raw / name, url) for name, url in SOURCES.items()]
        tasks += [pool.submit(lambda year: list(espn_pages(raw, year, retrieve=True)), year)
                  for year in ESPN_YEARS]
        for task in tasks:
            task.result()


def manifest(raw):
    entries = dict(SOURCES)
    for year in ESPN_YEARS:
        entries.update((path.name, url) for path, url, _ in espn_pages(raw, year))
    return {name: {"url": url, "sha256": hashlib.sha256((raw / name).read_bytes()).hexdigest()}
            for name, url in entries.items()}


def save_json(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

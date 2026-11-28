"""Download the AdventureWorks Sales sample workbook (idempotent).

Source: https://github.com/microsoft/powerbi-desktop-samples
        folder "AdventureWorks Sales Sample" (MIT licence, Microsoft)
If the download is blocked, open the URL below in a browser and save the file as
data/raw/AdventureWorks_Sales.xlsx.
"""
import sys
import urllib.request
from pathlib import Path

URL = ("https://raw.githubusercontent.com/microsoft/powerbi-desktop-samples/main/"
       "AdventureWorks%20Sales%20Sample/AdventureWorks%20Sales.xlsx")
DEST = Path(__file__).resolve().parents[1] / "data" / "raw" / "AdventureWorks_Sales.xlsx"


def main() -> int:
    DEST.parent.mkdir(parents=True, exist_ok=True)
    if DEST.exists() and DEST.stat().st_size > 1_000_000:
        print(f"Already present: {DEST} ({DEST.stat().st_size / 1e6:.1f} MB). Skipping download.")
        return 0
    print(f"Downloading {URL}")
    urllib.request.urlretrieve(URL, DEST)
    print(f"Saved {DEST} ({DEST.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

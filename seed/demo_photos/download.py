"""Download the 16 demo photos listed in manifest.json into this folder.

Run on your own computer (not on PythonAnywhere):  python seed/demo_photos/download.py
Needs only the Python standard library. Safe to run again: files that already exist are skipped.
"""

import json
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
HEADERS = {"User-Agent": "CKRealEstateStudentProject/1.0 (ISQA 8210 team project; photo download)"}


def fetch(url, target):
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read()
    if len(data) < 5000:
        raise ValueError(f"only {len(data)} bytes received")
    target.write_bytes(data)


def main():
    manifest = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
    failed = []
    for listing in manifest["listings"]:
        for photo in listing["photos"]:
            target = HERE / photo["file"]
            if target.exists():
                print(f"have     {photo['file']}")
                continue
            try:
                fetch(photo["download"], target)
                print(f"saved    {photo['file']}")
            except Exception as error:
                failed.append(photo)
                print(f"FAILED   {photo['file']}: {error}")
            time.sleep(1)
    if failed:
        print("\nDownload these by hand and save them under the file name shown:")
        for photo in failed:
            print(f"  {photo['file']}  <-  {photo['source']}")
        sys.exit(1)
    print("\nAll 16 photos are in place.")


if __name__ == "__main__":
    main()

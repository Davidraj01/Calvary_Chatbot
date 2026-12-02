from io import BytesIO
from pathlib import Path
import re
import sys
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from bible import BOOK_NAMES


DESTINATION = ROOT / "data" / "english_bible"
ARCHIVE_URL = "https://ebible.org/Scriptures/engwebp_usfm.zip"
SOURCE_NOTICE = (
    "World English Bible (WEB), 66-book edition (WEBP).\n"
    "Source: https://ebible.org/find/details.php?id=engwebp\n"
    "The text is public domain. The name World English Bible is a trademark of eBible.org.\n"
)


def main() -> None:
    request = urllib.request.Request(
        ARCHIVE_URL,
        headers={"User-Agent": "Calvary-Care-English-Bible-Setup"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        archive_bytes = response.read()

    books = {}
    with zipfile.ZipFile(BytesIO(archive_bytes)) as archive:
        for info in archive.infolist():
            if info.is_dir() or not info.filename.lower().endswith(".usfm"):
                continue
            contents = archive.read(info)
            id_match = re.search(rb"(?m)^\\id\s+(\S+)", contents)
            if id_match:
                code = id_match.group(1).decode("ascii").upper()
                if code in BOOK_NAMES:
                    books[code] = contents

    if set(books) != set(BOOK_NAMES):
        missing = sorted(set(BOOK_NAMES) - set(books))
        raise RuntimeError(
            f"Expected all {len(BOOK_NAMES)} Bible books; found {len(books)}. "
            f"Missing codes: {', '.join(missing)}"
        )

    DESTINATION.mkdir(parents=True, exist_ok=True)
    for code, contents in books.items():
        (DESTINATION / f"{code}.usfm").write_bytes(contents)
    (DESTINATION / "SOURCE.txt").write_text(SOURCE_NOTICE, encoding="utf-8")
    print(f"Installed all {len(books)} WEB books in {DESTINATION}")
    print("Source and public-domain notice are in SOURCE.txt.")


if __name__ == "__main__":
    main()

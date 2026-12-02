from io import BytesIO
from pathlib import Path
import urllib.request
import zipfile


ROOT = Path(__file__).resolve().parents[1]
DESTINATION = ROOT / "data" / "tamil_bible"
COMMIT = "c4f4695592040f2dde010a9e1192d36690376342"
ARCHIVE_URL = f"https://codeload.github.com/FreeBiblesIndia/Tamil_Bible/zip/{COMMIT}"
EXPECTED_BOOK_FILES = 66


def main() -> None:
    request = urllib.request.Request(
        ARCHIVE_URL,
        headers={"User-Agent": "Calvary-Care-Tamil-Bible-Setup"},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        archive_bytes = response.read()

    with zipfile.ZipFile(BytesIO(archive_bytes)) as archive:
        book_files = {}
        license_bytes = None
        for info in archive.infolist():
            path_parts = Path(info.filename).parts
            if info.is_dir():
                continue
            if path_parts[-1].casefold() == "license.md":
                license_bytes = archive.read(info)
            elif "usfm" in path_parts and path_parts[-1].lower().endswith(".usfm"):
                book_files[path_parts[-1]] = archive.read(info)

    if len(book_files) != EXPECTED_BOOK_FILES:
        raise RuntimeError(
            f"Expected {EXPECTED_BOOK_FILES} USFM book files; found {len(book_files)}."
        )
    if license_bytes is None:
        raise RuntimeError("The source repository did not include its license file.")

    DESTINATION.mkdir(parents=True, exist_ok=True)
    for filename, contents in book_files.items():
        (DESTINATION / filename).write_bytes(contents)
    (DESTINATION / "LICENSE.md").write_bytes(license_bytes)

    print(f"Installed {len(book_files)} Tamil Bible books in {DESTINATION}")
    print("License and attribution details are in LICENSE.md.")


if __name__ == "__main__":
    main()

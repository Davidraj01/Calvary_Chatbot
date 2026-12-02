from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
import re


BIBLE_DIRS = {
    "en": Path(__file__).resolve().parent / "data" / "english_bible",
    "ta": Path(__file__).resolve().parent / "data" / "tamil_bible",
}

BOOK_NAMES = {
    "GEN": "Genesis", "EXO": "Exodus", "LEV": "Leviticus", "NUM": "Numbers",
    "DEU": "Deuteronomy", "JOS": "Joshua", "JDG": "Judges", "RUT": "Ruth",
    "1SA": "1 Samuel", "2SA": "2 Samuel", "1KI": "1 Kings", "2KI": "2 Kings",
    "1CH": "1 Chronicles", "2CH": "2 Chronicles", "EZR": "Ezra", "NEH": "Nehemiah",
    "EST": "Esther", "JOB": "Job", "PSA": "Psalms", "PRO": "Proverbs",
    "ECC": "Ecclesiastes", "SNG": "Song of Solomon", "ISA": "Isaiah",
    "JER": "Jeremiah", "LAM": "Lamentations", "EZK": "Ezekiel", "DAN": "Daniel",
    "HOS": "Hosea", "JOL": "Joel", "AMO": "Amos", "OBA": "Obadiah",
    "JON": "Jonah", "MIC": "Micah", "NAM": "Nahum", "HAB": "Habakkuk",
    "ZEP": "Zephaniah", "HAG": "Haggai", "ZEC": "Zechariah", "MAL": "Malachi",
    "MAT": "Matthew", "MRK": "Mark", "LUK": "Luke", "JHN": "John",
    "ACT": "Acts", "ROM": "Romans", "1CO": "1 Corinthians", "2CO": "2 Corinthians",
    "GAL": "Galatians", "EPH": "Ephesians", "PHP": "Philippians", "COL": "Colossians",
    "1TH": "1 Thessalonians", "2TH": "2 Thessalonians", "1TI": "1 Timothy",
    "2TI": "2 Timothy", "TIT": "Titus", "PHM": "Philemon", "HEB": "Hebrews",
    "JAS": "James", "1PE": "1 Peter", "2PE": "2 Peter", "1JN": "1 John",
    "2JN": "2 John", "3JN": "3 John", "JUD": "Jude", "REV": "Revelation",
}

ENGLISH_BOOK_ALIASES = {
    "Psalms": ("Psalm",),
    "Song of Solomon": ("Song of Songs",),
}

USFM_MARKER = re.compile(r"\\\+?[a-z][a-z0-9-]*\*?", re.IGNORECASE)
USFM_NOTE = re.compile(r"\\\+?[fx]\s.*?\\\+?[fx]\*", re.IGNORECASE)
USFM_WORD = re.compile(r"\\\+?w\s+(.*?)\|.*?\\\+?w\*", re.IGNORECASE)
VERSE_LINE = re.compile(r"^\\v\s+(\d+)(?:-\d+)?\s*(.*)$")
CHAPTER_LINE = re.compile(r"^\\c\s+(\d+)")
ID_LINE = re.compile(r"^\\id\s+(\S+)")
HEADER_LINE = re.compile(r"^\\h\s+(.+?)\s*$")
WORD_PATTERN = re.compile(r"[^\W_]+", re.UNICODE)
REFERENCE_PATTERN = re.compile(
    r"(?P<chapter>\d{1,3})(?:\s*:\s*(?P<start>\d+)(?:\s*[-–]\s*(?P<end>\d+))?)?"
)


@dataclass(frozen=True)
class BibleVerse:
    book: str
    display_book: str
    chapter: int
    verse: int
    text: str

    @property
    def reference(self) -> str:
        return f"{self.book} {self.chapter}:{self.verse}"


def parse_usfm_text(text: str) -> list[BibleVerse]:
    book_code = ""
    display_book = ""
    chapter = 0
    verses: list[BibleVerse] = []

    for line in text.splitlines():
        id_match = ID_LINE.match(line)
        if id_match:
            book_code = id_match.group(1).upper()
            continue
        header_match = HEADER_LINE.match(line)
        if header_match:
            display_book = header_match.group(1).strip()
            continue
        chapter_match = CHAPTER_LINE.match(line)
        if chapter_match:
            chapter = int(chapter_match.group(1))
            continue
        verse_match = VERSE_LINE.match(line)
        if verse_match and book_code in BOOK_NAMES and chapter:
            verse_number = int(verse_match.group(1))
            verse_text = USFM_NOTE.sub("", verse_match.group(2))
            verse_text = USFM_WORD.sub(r"\1", verse_text)
            verse_text = USFM_MARKER.sub("", verse_text).strip()
            verse_text = re.sub(r"\s+", " ", verse_text)
            if verse_text:
                verses.append(BibleVerse(
                    BOOK_NAMES[book_code], display_book or BOOK_NAMES[book_code],
                    chapter, verse_number, verse_text,
                ))
    return verses


@lru_cache(maxsize=1)
def load_bible(language: str) -> tuple[BibleVerse, ...]:
    data_dir = BIBLE_DIRS[language]
    if not data_dir.is_dir():
        return ()
    files = sorted(data_dir.glob("*.usfm"))
    if not files:
        return ()

    verses = []
    for path in files:
        verses.extend(parse_usfm_text(path.read_text(encoding="utf-8")))
    return tuple(verses)


@lru_cache(maxsize=1)
def load_tamil_bible() -> tuple[BibleVerse, ...]:
    return load_bible("ta")


@lru_cache(maxsize=1)
def load_english_bible() -> tuple[BibleVerse, ...]:
    return load_bible("en")


def _requested_language(message: str) -> str:
    lowered = message.casefold()
    if re.search(r"\benglish\b|\bwebp?\b", lowered):
        return "en"
    if re.search(r"[\u0b80-\u0bff]", message) or re.search(r"\btamil\b", lowered):
        return "ta"
    return "en"


def _find_reference(message: str, verses: tuple[BibleVerse, ...]) -> list[BibleVerse]:
    aliases = set()
    for name in BOOK_NAMES.values():
        aliases.add(name)
        aliases.update(ENGLISH_BOOK_ALIASES.get(name, ()))
    aliases.update(verse.display_book for verse in verses if verse.display_book)

    for alias in sorted(aliases, key=len, reverse=True):
        match = re.search(
            rf"(?<![\w]){re.escape(alias)}\s+{REFERENCE_PATTERN.pattern}",
            message,
            flags=re.IGNORECASE,
        )
        if not match:
            continue
        chapter = int(match.group("chapter"))
        start = int(match.group("start") or 1)
        end = int(match.group("end")) if match.group("end") else (
            start if match.group("start") else None
        )
        book = next(
            (verse.book for verse in verses
             if verse.book.casefold() == alias.casefold()
             or verse.display_book.casefold() == alias.casefold()),
            None,
        )
        if not book:
            book = next(
                (name for name in BOOK_NAMES.values()
                 if name.casefold() == alias.casefold()
                 or alias in ENGLISH_BOOK_ALIASES.get(name, ())),
                None,
            )
        if not book:
            continue
        return [
            verse for verse in verses
            if verse.book == book and verse.chapter == chapter and verse.verse >= start
            and (end is None or verse.verse <= end)
        ][:12]
    return []


def retrieve_passages(message: str, verses: tuple[BibleVerse, ...] | None = None) -> list[BibleVerse]:
    bible = verses if verses is not None else (
        load_tamil_bible() if _requested_language(message) == "ta" else load_english_bible()
    )
    if not bible:
        return []

    reference_matches = _find_reference(message, bible)
    if reference_matches:
        return reference_matches

    stop_words = {
        "about", "and", "are", "bible", "can", "for", "from", "give", "help",
        "how", "is", "me", "of", "please", "show", "tell", "the", "this",
        "verse", "what", "where", "which", "who", "why", "with", "word",
        "என்ன", "எப்படி", "எங்கே", "எது", "ஒரு", "மற்றும்", "பற்றி", "வேண்டும்",
    }
    query_words = {
        word.casefold() for word in WORD_PATTERN.findall(message)
        if not word.isdecimal() and word.casefold() not in stop_words and len(word) > 1
    }
    if not query_words:
        return []

    ranked = []
    for position, verse in enumerate(bible):
        verse_words = {word.casefold() for word in WORD_PATTERN.findall(verse.text)}
        score = len(query_words & verse_words)
        if score:
            ranked.append((score, position, verse))
    ranked.sort(key=lambda result: (-result[0], result[1]))
    return [verse for _, _, verse in ranked[:5]]


def format_verses_only(verses: list[BibleVerse]) -> str:
    return "\n\n".join(verse.text for verse in verses)

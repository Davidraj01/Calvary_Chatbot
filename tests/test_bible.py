import unittest

from bible import BibleVerse, format_verses_only, parse_usfm_text, retrieve_passages


class TamilBibleRetrievalTests(unittest.TestCase):
    def setUp(self):
        self.verses = parse_usfm_text(
            "\\id JHN\n"
            "\\h யோவான்\n"
            "\\c 3\n"
            "\\v 16 தேவன் உலகத்தில் அன்புகூர்ந்தார்.\n"
            "\\v 17 தேவன் தம்முடைய குமாரனை அனுப்பினார்.\n"
            "\\c 4\n"
            "\\v 1 இது வேறு அதிகாரம்.\n"
        )
        self.english_verses = parse_usfm_text(
            "\\id JHN\n"
            "\\h John\n"
            "\\c 3\n"
            "\\v 16 For God so loved the world.\\f + \\fr 3:16 \\ft Footnote text.\\f*\n"
            "\\v 17 God sent his Son.\n"
        )

    def test_reference_returns_requested_verse_range(self):
        found = retrieve_passages("John 3:16-17", self.verses)

        self.assertEqual([verse.verse for verse in found], [16, 17])
        self.assertEqual(found[0].reference, "John 3:16")

    def test_tamil_book_name_resolves_reference(self):
        found = retrieve_passages("யோவான் 3:17", self.verses)

        self.assertEqual([verse.text for verse in found], ["தேவன் தம்முடைய குமாரனை அனுப்பினார்."])

    def test_chapter_reference_returns_chapter_verses(self):
        found = retrieve_passages("John 3", self.verses)

        self.assertEqual([verse.verse for verse in found], [16, 17])

    def test_keyword_query_retrieves_matching_tamil_verse(self):
        found = retrieve_passages("தேவன் குமாரனை", self.verses)

        self.assertEqual(found[0], BibleVerse(
            "John", "யோவான்", 3, 17, "தேவன் தம்முடைய குமாரனை அனுப்பினார்."
        ))

    def test_english_reference_returns_english_verse_without_footnotes(self):
        found = retrieve_passages("John 3:16", self.english_verses)

        self.assertEqual(found[0].display_book, "John")
        self.assertEqual(found[0].text, "For God so loved the world.")

    def test_plus_word_markers_are_removed_from_english_text(self):
        verses = parse_usfm_text(
            "\\id JHN\n"
            "\\c 3\n"
            "\\v 16 \\+w what|strong=\"G5101\"\\+w* does "
            "\\+w God|strong=\"G2316\"\\+w* do?\n"
        )

        self.assertEqual(verses[0].text, "what does God do?")

    def test_verse_format_contains_no_commentary_or_attribution(self):
        found = retrieve_passages("John 3:16", self.verses)

        self.assertEqual(format_verses_only(found), "தேவன் உலகத்தில் அன்புகூர்ந்தார்.")


if __name__ == "__main__":
    unittest.main()

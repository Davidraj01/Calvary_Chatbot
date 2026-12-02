import asyncio
import unittest
from unittest.mock import patch

from bible import BibleVerse, format_verses_only
from main import ChatRequest, chat


class BibleChatTests(unittest.TestCase):
    @patch("main.retrieve_passages")
    def test_bible_lookup_returns_only_retrieved_verses(self, retrieve_mock):
        request = ChatRequest(message="John 3:16")
        verses = [BibleVerse("John", "John", 3, 16, "For God so loved the world.")]
        retrieve_mock.return_value = verses

        response = asyncio.run(chat(request))

        self.assertEqual(response.reply, format_verses_only(verses))
        self.assertNotIn("Source:", response.reply)
        self.assertNotIn("FreeBiblesIndia", response.reply)


if __name__ == "__main__":
    unittest.main()

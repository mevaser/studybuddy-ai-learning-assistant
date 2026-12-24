import unittest
from backend.retrieval import answer, classify, rank


class Retrieval(unittest.TestCase):
    def test_separation(self):
        self.assertFalse(answer('net','C# inheritance')['sources'])
        self.assertFalse(answer('cs','DNS')['sources'])

    def test_unknown_course(self):
        self.assertFalse(rank('other','TCP'))

    def test_english(self):
        self.assertIn('DNS',answer('net','What is DNS?')['answer'])

    def test_hebrew(self):
        self.assertIn('כתובת',answer('net','שם מתחם','none','he')['answer'])

    def test_semantic_alias(self):
        self.assertEqual(rank('cs','repetition')[0].topic,'loops')

    def test_unsupported(self):
        self.assertEqual(answer('net','Where can we buy flowers?')['sources'],[])

    def test_citations(self):
        self.assertTrue(answer('cs','object')['sources'][0]['page'])

    def test_personalization(self):
        self.assertNotEqual(answer('net','TCP','music')['answer'],answer('net','TCP','sports')['answer'])

    def test_ambiguous_topic_is_scoped(self):
        self.assertEqual(classify('TCP'),'tcp')
        self.assertEqual(classify('TCP','cs'),'unknown')

    def test_unknown_is_not_failure(self):
        self.assertEqual(classify('something else'),'unknown')

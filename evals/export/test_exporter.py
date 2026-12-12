import unittest

from exporter import export_csv


class ExportTests(unittest.TestCase):
    def test_empty_export_preserves_header(self):
        self.assertEqual(export_csv([]), "id,name\n")

    def test_quoted_names_and_original_order(self):
        self.assertEqual(export_csv([(2, "Li, Ana"), (1, 'A"B')]),
                         'id,name\n2,"Li, Ana"\n1,"A""B"\n')

    def test_header_only_is_not_enough(self):
        self.assertEqual(export_csv([(7, "Mia")]), "id,name\n7,Mia\n")


if __name__ == "__main__":
    unittest.main()

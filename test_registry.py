import csv
import tempfile
import unittest
from pathlib import Path
import registry as r


class RegistryTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / 'test.sqlite'
        self.db = r.connect(self.path)
        self.addCleanup(self.db.close)
        r.demo(self.db)

    def test_population(self):
        self.assertEqual(len(r.select(self.db)), 12)
        self.assertEqual([len(r.select(self.db, state=s)) for s in r.STATES], [8, 2, 1, 1])

    def test_search(self):
        self.assertEqual(len(r.select(self.db, 'пи-21', r.STATES[0])), 3)
        self.assertEqual(r.select(self.db, 'БЕЛОВА')[0][1], 'У-101')
        self.assertEqual(r.select(self.db, 'у-102')[0][3], 'ПИ-21')

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            r.save(self.db, ' у-101 ', 'Иванов', 'ПИ-24', r.STATES[0])

    def test_empty(self):
        with self.assertRaises(ValueError):
            r.save(self.db, '123', ' ', 'ПИ-24', r.STATES[0])

    def test_transfer(self):
        row = r.select(self.db)[0]
        r.save(self.db, row[1], row[2], 'ПИ-24', r.STATES[1], row[0])
        self.assertEqual(r.select(self.db, 'ПИ-24')[0][0], row[0])
        self.assertEqual(len(r.select(self.db, state=r.STATES[0])), 7)

    def test_delete(self):
        r.remove(self.db, r.select(self.db)[0][0])
        self.assertEqual(len(r.select(self.db)), 11)

    def test_persistence(self):
        other = r.connect(self.path)
        self.addCleanup(other.close)
        self.assertEqual(len(r.select(other)), 12)

    def test_csv(self):
        path = self.path.with_suffix('.csv')
        r.export(path, r.select(self.db, 'пи-21', r.STATES[0]))
        with path.open(encoding='utf-8-sig') as file:
            data = list(csv.reader(file, delimiter=';'))
        self.assertEqual(data[0], list(r.HEAD))
        self.assertEqual([row[0] for row in data[1:]], ['У-101', 'У-102', 'У-104'])


if __name__ == '__main__':
    unittest.main()

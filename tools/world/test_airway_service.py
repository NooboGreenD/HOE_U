"""Regression checks for the saved flight schedule. No Unreal or terrain imports."""
import copy
import importlib.util
import pathlib
import unittest


def service_module():
    path = pathlib.Path(__file__).with_name("airways.py")
    spec = importlib.util.spec_from_file_location("hoe_airways", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class SavedFlights(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.api = service_module()
        cls.sample = cls.api.load_service()

    def test_roundtrip(self):
        data = copy.deepcopy(self.sample)
        self.api.validate_service(data)
        self.assertEqual(self.sample, data)
        self.assertEqual(2882, sum(len(line["keys"]) for line in data["lines"]))

    def test_reject_incomplete_or_displaced_service(self):
        def change(data, keys, value):
            for key in keys[:-1]:
                data = data[key]
            data[keys[-1]] = value

        for keys, value in [
            (["masts", "pristan", "x"], 0),
            (["masts", "customs", "yaw"], float("nan")),
            (["lines"], []),
            (["lines", 1, "ships"], ["missing"]),
            (["lines", 0, "stops", 1, 1], 0),
            (["lines", 1, "keys", 300, 2], float("inf")),
            (["lines", 1, "keys", 250, 1], 0),
            (["lines", 0, "keys", -1, 3], 0),
        ]:
            with self.subTest(keys=keys):
                data = copy.deepcopy(self.sample)
                change(data, keys, value)
                with self.assertRaises(ValueError):
                    self.api.validate_service(data)


if __name__ == "__main__":
    unittest.main()

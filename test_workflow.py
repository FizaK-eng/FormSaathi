import unittest
from pathlib import Path

class WorkflowTest(unittest.TestCase):
    def test_web_module_exists(self):
        self.assertTrue(Path('webapp.py').exists(), 'web backend is required')

if __name__ == '__main__': unittest.main()

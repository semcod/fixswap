import unittest
from unittest.mock import patch
from fixswap.integrations import unload, inventory
from fixswap.bus import handlers
class IntegrationTests(unittest.TestCase):
    def test_plan(self):
        with patch('fixswap.integrations.ollama') as api:
            self.assertFalse(unload('model')['apply']); api.assert_not_called()
    def test_confirmation(self):
        with self.assertRaises(ValueError): unload('model',apply=True)
    def test_unload(self):
        with patch('fixswap.integrations.ollama',side_effect=[{'models':[{'name':'m'}]}, {}, {'models':[]}]) as api:
            self.assertFalse(unload('m',apply=True,confirm=True)['still_loaded']); self.assertEqual(api.call_count,3)
    def test_unavailable(self):
        with patch('fixswap.integrations.ollama',side_effect=OSError),patch('fixswap.integrations.request',side_effect=OSError):
            self.assertEqual(inventory()['docker']['status'],'unavailable')
    def test_bus(self):
        self.assertEqual(handlers()['ollama/unload'][1],'operator')

"""Optional real Streamlit AppTest checks; no real Ghidra needed."""
from pathlib import Path
import importlib.util
import shutil
import tempfile
import unittest
import uuid
from unittest.mock import patch

from benchmark.core.paths import ROOT
from benchmark.ui.dependencies import add_local_packages
add_local_packages()


@unittest.skipUnless(importlib.util.find_spec('streamlit'), 'Install benchmark/requirements-ui.txt to test GUI')
class ManagerUI(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Ordinary workspace directories avoid Python 3.14 Windows temp ACL issues.
        cls.temp_paths = []
        def normal_temp(*args, **kwargs):
            path = ROOT / 'benchmark/runs' / ('ui-temp-' + uuid.uuid4().hex)
            path.mkdir(parents=True)
            cls.temp_paths.append(path)
            return str(path)
        with patch('tempfile.mkdtemp', normal_temp):
            from streamlit.testing.v1 import AppTest
        cls.AppTest = AppTest

    def app(self):
        return self.AppTest.from_file(str(ROOT / 'benchmark/ui/app.py'), default_timeout=30).run()

    def test_setup_and_all_pages_render(self):
        app = self.app()
        self.assertFalse(app.exception)
        for page in ('Test Cases', 'Configure Run', 'Results'):
            app.radio[0].set_value(page).run()
            self.assertFalse(app.exception, page)
            self.assertFalse(app.error, page)

    def test_replay_through_gui_uses_real_core_and_displays_metrics(self):
        app = self.app()
        app.radio[0].set_value('Configure Run').run()
        next(w for w in app.selectbox if w.label == 'Execution').set_value('replay').run()
        next(b for b in app.button if b.label == 'Run benchmark').click().run(timeout=30)
        self.assertFalse(app.exception)
        self.assertFalse(app.error)
        records = app.session_state['last_runs']
        self.assertEqual(records[0]['status'], 'PASS')
        self.assertEqual(records[0]['cases'][0]['baseline']['targets'], ['0x10080', '0x100a0'])
        self.assertTrue(app.dataframe)

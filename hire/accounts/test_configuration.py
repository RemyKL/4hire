from pathlib import Path
from tempfile import TemporaryDirectory
from django.test import SimpleTestCase


class LocalConfigurationTests(SimpleTestCase):
    def test_environment_overrides_file_and_quotes_are_supported(self):
        from hire.configuration import geoapify_key
        with TemporaryDirectory() as directory:
            path = Path(directory) / '.env'
            path.write_text('# Local settings\nGEOAPIFY_API_KEY="test-local-key"\n')
            self.assertEqual(geoapify_key(path, {}), 'test-local-key')
            self.assertEqual(geoapify_key(path, {'GEOAPIFY_API_KEY': 'server-key'}), 'server-key')
            self.assertEqual(geoapify_key(path, {'GEOAPIFY_API_KEY': ''}), '')

    def test_missing_file_and_unrelated_settings_are_ignored(self):
        from hire.configuration import geoapify_key
        with TemporaryDirectory() as directory:
            path = Path(directory) / '.env'
            self.assertEqual(geoapify_key(path, {}), '')
            path.write_text('OTHER_SETTING=ignored\n')
            self.assertEqual(geoapify_key(path, {}), '')

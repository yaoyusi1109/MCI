"""Publication safety tests; no Gurobi, network or original run mutation."""
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET
import zipfile

SPEC = importlib.util.spec_from_file_location(
    'publish_results', Path(__file__).resolve().parents[1] / 'reporting/publish_results.py')
publisher = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(publisher)


def workbook(text):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, 'w') as archive:
        archive.writestr('docProps/core.xml',
                        '<core><creator>Example Author</creator><lastModifiedBy>Example</lastModifiedBy></core>')
        archive.writestr('xl/worksheets/sheet1.xml', text)
    return buffer.getvalue()


class PublicationTests(unittest.TestCase):
    def test_public_source_url_home_path_is_not_a_personal_directory(self):
        publisher.screen(b'https://www.miemss.org/home/hospitals/specialty-referral-centers', 'source URL')

    def test_actual_user_home_paths_are_still_rejected(self):
        for value in (b'/home/example/data', b'"/Users/example/data"', b'C:/Users/example/data', b'C:\\Users\\example\\data'):
            with self.subTest(path_type=value[:7]), self.assertRaisesRegex(ValueError,'Sensitive content'):
                publisher.screen(value,'local path fixture')

    def test_failed_ed_audit_blocks_publication_despite_internal_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            summary={'validation':{'status':'PASS','issues':[]}}
            files={'integrated_results.json':{'summary':summary},'simulation_summary.json':summary,
                   'resolved_config.json':{},'inventory_selection.json':{},
                   'ed_experiment_validation.json':{'status':'FAIL'}}
            for name,value in files.items():(root/name).write_text(json.dumps(value),encoding='utf-8')
            with patch.object(publisher,'ARTIFACTS',tuple(n for n in files if n!='ed_experiment_validation.json')),patch.object(publisher,'SNAPSHOT',()):
                with self.assertRaisesRegex(ValueError,'ED experiment validation failed'):
                    publisher.prepare_run(root)

    def test_failed_full_baseline_audit_blocks_publication_despite_internal_pass(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            summary={'validation':{'status':'PASS','issues':[]}}
            files={'integrated_results.json':{'summary':summary},'simulation_summary.json':summary,
                   'resolved_config.json':{},'inventory_selection.json':{},
                   'baseline_validation.json':{'status':'FAIL'}}
            for name,value in files.items():(root/name).write_text(json.dumps(value),encoding='utf-8')
            with patch.object(publisher,'ARTIFACTS',tuple(n for n in files if n!='baseline_validation.json')),patch.object(publisher,'SNAPSHOT',()):
                with self.assertRaisesRegex(ValueError,'Full baseline validation failed'):
                    publisher.prepare_run(root)

    def test_metadata_removed_without_cell_changes(self):
        cells = b'<worksheet><value>19.5</value></worksheet>'
        with zipfile.ZipFile(io.BytesIO(publisher.workbook_copy(workbook(cells)))) as archive:
            self.assertEqual(archive.read('xl/worksheets/sheet1.xml'), cells)
            self.assertEqual(len(ET.fromstring(archive.read('docProps/core.xml'))), 0)

    def test_decoded_xml_email_is_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Sensitive content'):
            publisher.workbook_copy(workbook('<sheet>example&#64;example.org</sheet>'))

    def test_sensitive_value_not_exposed_in_error(self):
        with self.assertRaises(ValueError) as caught:
            publisher.screen(b'WLSSECRET=FAKE_TEST_VALUE', 'test artifact')
        self.assertNotIn('FAKE_TEST_VALUE', str(caught.exception))

    def test_existing_publication_is_never_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'run'
            target.mkdir()
            marker = target / 'marker.txt'
            marker.write_text('preserve')
            with patch.object(publisher, 'prepare_run', return_value=('run', {}, {})):
                with self.assertRaises(FileExistsError):
                    publisher.publish_runs([(Path('source'), None)], directory)
            self.assertEqual(marker.read_text(), 'preserve')

    def test_failed_preflight_publishes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(publisher, 'prepare_run', side_effect=[
                    ('first', {'safe.txt': b'safe'}, {}), ValueError('invalid second run')]):
                with self.assertRaises(ValueError):
                    publisher.publish_runs([(Path('a'), None), (Path('b'), None)], directory)
            self.assertEqual(list(Path(directory).iterdir()), [])


if __name__ == '__main__':
    unittest.main()

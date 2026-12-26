from pathlib import Path
import unittest,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1]
class HomeRefresh(unittest.TestCase):
    def test_all_home_rows_use_stable_provider_order(self):
        xml=ET.parse(ROOT/'xml/Includes_MDM.xml')
        rows=[e for e in xml.iter('content') if (e.text or '').startswith('$VAR[MDMWidget')]
        self.assertEqual(len(rows),12)
        self.assertTrue(all(e.get('sortby')=='programcount' and e.get('sortorder')=='ascending' for e in rows))
        self.assertTrue(all(e.get('limit')=='12' for e in rows))
    def test_progress_list_and_artwork_revisions_still_drive_refresh(self):
        xml=ET.parse(ROOT/'xml/Includes_MDM.xml')
        variables={e.get('name'):''.join(e.itertext()) for e in xml.findall('variable')}
        for name in ('MDMWidgetContinueURL','MDMWidgetNextURL'):
            self.assertIn('mdm_home_continue_revision',variables[name])
        self.assertIn('mdm_home_my_list_revision',variables['MDMWidgetListURL'])
        for name in ('MDMWidgetMovieURL','MDMWidgetTVURL','MDMWidgetChristmasURL'):
            self.assertIn('mdm_artwork_revision',variables[name])
    def test_skin_requires_flix_with_provider_order_support(self):
        root=ET.parse(ROOT/'addon.xml').getroot()
        self.assertEqual(root.find('./requires/import[@addon="plugin.video.mdm.flix"]').get('version'),'0.17.45')
if __name__=='__main__':unittest.main()

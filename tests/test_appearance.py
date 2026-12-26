import importlib.util,json,re,sys,types,unittest
from pathlib import Path
from itertools import product
from unittest.mock import Mock,patch
import xml.etree.ElementTree as E

ROOT=Path(__file__).resolve().parents[1]

def luminance(value):
    rgb=[int(value[-6:][i:i+2],16)/255 for i in (0,2,4)]
    return sum(w*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for w,x in zip((.2126,.7152,.0722),rgb))
def contrast(a,b):
    x,y=sorted((luminance(a),luminance(b)));return (y+.05)/(x+.05)

class Layout(unittest.TestCase):
    def setUp(self):self.inc=E.parse(ROOT/'xml/Includes_MDM.xml').getroot()
    def test_trailer_loading_notice_is_passive_and_scoped_to_owned_loading(self):
        notice=self.inc.find("include[@name='MDMTrailerLoadingNotice']")
        self.assertIsNotNone(notice)
        self.assertEqual(notice.find('control/visible').text,'!String.IsEmpty(Window(home).Property(mdm_trailer_loading))')
        self.assertTrue(all(c.get('type') in ('image','label','group') for c in notice.iter('control')))
        self.assertEqual(notice.find(".//control[@type='label']/label").text,'Trailer loading...')
        for name in ('Home.xml','MDMTitlePanel.xml','DialogBusy.xml','DialogExtendedProgressBar.xml'):
            self.assertIn('MDMTrailerLoadingNotice',(ROOT/'xml'/name).read_text(encoding='utf-8'))

    def test_all_xml_and_python_parse(self):
        for file in ROOT.rglob('*.xml'):
            if '.git' not in file.parts:E.parse(file)
        for file in (ROOT/'default.py',ROOT/'resources/appearance.py'):
            compile(file.read_text(encoding='utf-8'),str(file),'exec')
    def test_every_palette_has_matching_tokens_and_readable_text(self):
        themes=json.loads((ROOT/'resources/mdm_themes.json').read_text(encoding='utf-8'))
        self.assertEqual(len(themes),5)
        baseline=None
        for key in themes:
            colors={c.get('name'):c.text for c in E.parse(ROOT/f'colors/MDM-{key}.xml').getroot()}
            if baseline is None:baseline=set(colors)
            self.assertEqual(set(colors),baseline)
            for foreground,background in [('white','mdm_background'),('white','mdm_surface'),('grey','mdm_surface'),('white','button_focus'),('selected','mdm_surface')]:
                self.assertGreaterEqual(contrast(colors[foreground],colors[background]),4.5,(key,foreground,background))
        self.assertEqual((ROOT/'colors/defaults.xml').read_bytes(),(ROOT/'colors/MDM-midnight-amethyst.xml').read_bytes())
    def test_native_settings_control_contracts_are_retained(self):
        required={'DialogAddonSettings.xml':(3,5,7,8,9,10,11,12,13,14,15,28,29,30,60,9000),
                  'SettingsCategory.xml':(3,5,7,8,9,10,11,13,14,15,20,60)}
        for file,ids in required.items():
            found={e.get('id') for e in E.parse(ROOT/'xml'/file).iter('control')}
            found.update(e.get('value') for e in E.parse(ROOT/'xml'/file).iter('param') if e.get('name')=='id')
            self.assertTrue(set(map(str,ids))<=found,(file,set(map(str,ids))-found))
    def test_custom_windows_register_ids_and_remote_navigation(self):
        for file,window_id in [('Custom_1120_MDMappearance.xml','1120'),('Custom_1121_MDMSettings.xml','1121')]:
            tree=E.parse(ROOT/'xml'/file).getroot();self.assertEqual(tree.get('id'),window_id)
            buttons=tree.findall(".//control[@type='button']");ids={b.get('id') for b in buttons}
            self.assertIn(tree.findtext('defaultcontrol'),ids)
            for button in buttons:
                for direction in ('onup','ondown','onleft','onright'):
                    self.assertIn(button.findtext(direction),ids)
    def test_full_and_balanced_layouts_keep_all_preview_rail_ids(self):
        for name in ('MDMCinemaHome','MDMBalancedHome'):
            node=self.inc.find(f"include[@name='{name}']")
            self.assertEqual({int(c.get('id')) for c in node.findall('.//control') if c.get('type') in ('list','fixedlist')},{5300,5500,5400,5700,5100,5200})
            if name=='MDMBalancedHome':self.assertIsNotNone(node.find(".//control[@type='videowindow'][@id='5600']"))
            else:self.assertEqual(len(node.findall(".//control[@type='videowindow']")),6)
    def test_all_empty_row_combinations_route_to_nearest_populated_row(self):
        order=(5300,5500,5400,5700,5100,5200)
        for layout in ('MDMCinemaHome','MDMBalancedHome'):
            node=self.inc.find(f"include[@name='{layout}']")
            for flags in product((False,True),repeat=6):
                values=dict(zip(order,flags))
                for i,rid in enumerate(order):
                    rail=node.find(f".//control[@id='{rid}']")
                    for tag,targets in [('onup',reversed(order[:i])),('ondown',order[i+1:])]:
                        matches=[]
                        for a in rail.findall(tag):
                            condition=a.get('condition','True').replace('!String.IsEmpty(Window(home).Property(mdm_preview_active))','False').replace('String.IsEmpty(Window(home).Property(mdm_preview_active))','True')
                            condition=re.sub(r'(!?)Integer.IsGreater\(Container\((\d+)\).NumItems,0\)',lambda m:str(not values[int(m[2])] if m[1] else values[int(m[2])]),condition)
                            if all(bit.strip()=='True' for bit in condition.split(' + ')):matches.append(a.text)
                        fallback='103' if layout=='MDMCinemaHome' and tag=='onup' else 'noop'
                        self.assertEqual(matches,[next((str(t) for t in targets if values[t]),fallback)],(layout,rid,tag,flags))
    def test_full_rails_bootstrap_before_collapsing_empty_rows(self):
        for group in self.inc.findall("include[@name='MDMCinemaHome']/control[@id='5800']/control"):
            self.assertIn('!String.IsEqual(Window(home).Property(mdm_rows_ready),true)',group.findtext('visible'))
    def test_reference_layout_has_wide_selected_card_posters_and_small_subtext(self):
        layout=self.inc.find("include[@name='MDMNetflixRailLayout']/definition")
        self.assertGreater(int(layout.find('focusedlayout').get('width')),int(layout.find('itemlayout').get('width'))*2)
        text=E.tostring(layout,encoding='unicode')
        for field in ('mdm_home_subtitle','mdm_home_remaining','mdm_home_title_fallback','mdm_home_progress','ListItem.Art(clearlogo)'):
            self.assertIn(field,text)
        for progress in layout.findall(".//control[@type='progress']"):
            self.assertEqual(progress.find('midtexture').get('colordiffuse'),'mdm_accent')
    def test_flix_dialog_overrides_preserve_native_control_ids(self):
        folder=ROOT.parent/'plugin.video.mdm.flix/resources/skins/Default/1080i'
        for source in folder.glob('*.xml'):
            ids=lambda file:{e.get('id') for e in E.parse(file).iter('control') if e.get('id')}
            self.assertEqual(ids(source),ids(ROOT/'xml'/source.name))
    def test_theme_panel_assets_use_slices_and_home_keeps_readable_focus(self):
        for file in ROOT.joinpath('xml').glob('*.xml'):
            for e in E.parse(file).iter():
                if e.text=='mdm/panel.png':self.assertEqual(e.get('border'),'8',(file.name,e.tag))
        self.assertNotIn('$VAR[MDMHomeAccent]',(ROOT/'xml/Home.xml').read_text(encoding='utf-8'))

class Theme(unittest.TestCase):
    def setUp(self):
        self.xbmc=Mock();self.gui=Mock();self.xbmc.executeJSONRPC.return_value='{"result":true}'
        self.xbmc.getCondVisibility.return_value=False
        self.xbmc.getInfoLabel.return_value='old.xml';self.gui.Window.return_value.getProperty.return_value=''
        self.modules=patch.dict(sys.modules,{'xbmc':self.xbmc,'xbmcgui':self.gui});self.modules.start();self.addCleanup(self.modules.stop)
        spec=importlib.util.spec_from_file_location('mdm_appearance_under_test',ROOT/'resources/appearance.py');self.module=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.module)
    def test_chosen_palette_uses_kodi_setting_and_back(self):
        self.assertTrue(self.module.apply_theme('emerald'))
        request=json.loads(self.xbmc.executeJSONRPC.call_args.args[0])
        self.assertEqual(request['params'],dict(setting='lookandfeel.skincolors',value='MDM-emerald.xml'))
        self.xbmc.executebuiltin.assert_any_call('Action(Back)')
        self.assertTrue(all('device_mdm_theme' in c.args[0] or c.args[0]=='Action(Back)' for c in self.xbmc.executebuiltin.call_args_list))
    def test_rejected_colour_set_can_retry_and_does_not_navigate_back(self):
        self.xbmc.executeJSONRPC.return_value='{"result":false}'
        self.assertFalse(self.module.apply_theme('emerald'))
        self.xbmc.executebuiltin.assert_any_call('Skin.Reset(device_mdm_theme_ready)',True)
        self.assertNotIn('Action(Back)',[c.args[0] for c in self.xbmc.executebuiltin.call_args_list])
    def test_already_selected_default_still_initializes_home(self):
        self.xbmc.getInfoLabel.return_value='MDM-midnight-amethyst.xml'
        self.assertFalse(self.module.ensure_theme())
        self.xbmc.executebuiltin.assert_any_call('Skin.SetBool(device_mdm_theme_ready)',True)
    def test_saved_theme_is_not_overwritten_on_startup(self):
        self.xbmc.getCondVisibility.return_value=True
        self.assertFalse(self.module.ensure_theme());self.xbmc.executeJSONRPC.assert_not_called()
    def test_invalid_palette_cannot_change_any_setting(self):
        self.assertFalse(self.module.apply_theme('invalid'))
        self.xbmc.executebuiltin.assert_not_called();self.xbmc.executeJSONRPC.assert_not_called()

if __name__=='__main__':unittest.main()

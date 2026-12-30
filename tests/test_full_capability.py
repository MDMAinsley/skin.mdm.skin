import importlib.util
from pathlib import Path
import unittest

ROOT=Path(__file__).resolve().parents[1]
if not (ROOT/'resources/adaptive.py').exists():ROOT=Path('E:/lewis/Documents/MDM_Kodi_Addons/src/skin.mdm.skin')
spec=importlib.util.spec_from_file_location('capability_test',ROOT/'resources/adaptive.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
SPACE=2*1024**3

class Capability(unittest.TestCase):
    def test_both_measured_fire_sticks_default_to_full(self):
        for model,ram,speed in [('AFTKRT',1670,2000),('AFTMM',1793,1690)]:
            self.assertTrue(module.full_recommendation(ram,SPACE,dict(model=model,cores=4,mhz=speed,android=True))[0])
    def test_lite_and_unknown_two_gb_devices_are_not_promoted(self):
        self.assertFalse(module.full_recommendation(1800,SPACE,dict(model='OTHER',cores=4,mhz=1700,android=True))[0])
    def test_four_gb_marketed_device_allows_reserved_memory(self):
        self.assertTrue(module.full_recommendation(3584,SPACE,dict(cores=4,mhz=1800,android=True))[0])
    def test_other_comparable_fire_tv_models_qualify_but_lite_memory_does_not(self):
        cpu=dict(model='AFTNEW',cores=4,mhz=1800,android=True)
        self.assertTrue(module.full_recommendation(1700,SPACE,cpu)[0])
        self.assertFalse(module.full_recommendation(900,SPACE,cpu)[0])
    def test_measured_models_do_not_require_readable_sysfs_frequency(self):
        self.assertTrue(module.full_recommendation(1670,SPACE,dict(model='AFTKRT',cores=4,mhz=None,android=True))[0])
    def test_memory_alone_does_not_promote_a_weak_cpu(self):
        for cpu in [dict(cores=2,mhz=2400,android=True),dict(cores=4,mhz=1200,android=True),dict(cores=4,mhz=None,android=True)]:
            self.assertFalse(module.full_recommendation(8192,SPACE,cpu)[0])
    def test_low_storage_unknown_ram_and_manual_light_remain_conservative(self):
        cpu=dict(cores=4,mhz=2200,android=True)
        for memory,space,light in [(4096,512*1024**2,False),(None,SPACE,False),(4096,None,False),(4096,SPACE,True)]:
            self.assertFalse(module.full_recommendation(memory,space,cpu,light)[0])
    def test_desktop_four_core_device_can_use_full_without_linux_frequency_files(self):
        self.assertTrue(module.full_recommendation(8192,SPACE,dict(cores=4,mhz=None,android=False))[0])

if __name__=='__main__':unittest.main()

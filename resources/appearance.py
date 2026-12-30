"""Device-local MDM colour themes. Kodi owns loading and saving its colours."""
import json
import time
from pathlib import Path

import xbmc
import xbmcgui

DEFAULT = "midnight-amethyst"
THEMES = json.loads(Path(__file__).with_name("mdm_themes.json").read_text(encoding="utf-8"))


def apply_theme(key, *, initial=False):
    if key not in THEMES:
        return False
    # Save the one-time migration before Kodi's setter reloads the skin.
    # Existing accounts, home mode and playback settings are never touched.
    xbmc.executebuiltin("Skin.SetString(device_mdm_theme," + key + ")", True)
    xbmc.executebuiltin("Skin.SetBool(device_mdm_theme_ready)", True)
    request = dict(jsonrpc="2.0", id=1, method="Settings.SetSettingValue",
                   params=dict(setting="lookandfeel.skincolors", value="MDM-" + key + ".xml"))
    home = xbmcgui.Window(10000)
    saved = {key: home.getProperty(key) for key in ['mdm_home_rows_contract'] +
             ['mdm_home_row_'+slot+'_url' for slot in ('continue','next','my_list','movie','cinemas','tv')]}
    for key in saved:home.clearProperty(key)
    home.setProperty('mdm_home_reload_revision', str(time.monotonic_ns()))
    response = json.loads(xbmc.executeJSONRPC(json.dumps(request)))
    if response.get("result") is not True:
        for key, value in saved.items():home.setProperty(key, value)
        xbmc.executebuiltin("Skin.Reset(device_mdm_theme_ready)", True)
        if not initial:
            xbmcgui.Dialog().notification("MDM appearance", "Could not apply the theme. Please try again.")
        return False
    if not initial:
        xbmc.executebuiltin("Action(Back)")
    return True


def ensure_theme():
    if xbmc.getCondVisibility("Skin.HasSetting(device_mdm_theme_ready)"):
        return False
    # Guard failure on old Kodi versions: show the built-in default palette
    # instead of entering an endless reload loop.
    window = xbmcgui.Window(10000)
    if window.getProperty("mdm_theme_attempted"):
        return False
    window.setProperty("mdm_theme_attempted", "1")
    already_selected = xbmc.getInfoLabel("Skin.CurrentColourTheme") == "MDM-" + DEFAULT + ".xml"
    applied = apply_theme(DEFAULT, initial=True)
    # Kodi does not reload when the selected colour file is unchanged. Continue
    # home initialization in that case rather than leaving widgets uninitialized.
    return applied and not already_selected


def choose_theme():
    xbmc.executebuiltin("ActivateWindow(1120)")

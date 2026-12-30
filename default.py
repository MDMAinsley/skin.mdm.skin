"""Local home choice. Never changes the active skin, Flix preferences or accounts."""
import os
import re
import shutil
import sys
import time
import xbmc
import xbmcaddon
import xbmcgui
import xbmcvfs

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "resources"))
from adaptive import memory_mb, recommend, full_recommendation
from hardware import facts as hardware_facts
from appearance import ensure_theme, choose_theme, apply_theme


REPO_SETTING = "device_mdm_home_repository"
REPOSITORIES = {
    "repository.mdm.repo": "Public",
    "repository.mdm.repo.dev": "Dev",
}
MDM_ADDONS = {
    "plugin.video.mdm.flix": "Flix",
    "plugin.video.youtube": "YouTube (MDM Patched)",
    "script.mdm.core": "Core",
    "script.mdm.link": "Link",
    "script.mdm.conf": "Conf",
    "skin.mdm.skin": "Skin",
    "repository.mdm.repo": "Repo",
    "repository.mdm.repo.dev": "Dev Repo",
}
FLIX = "plugin.video.mdm.flix"
FLIX_URL = f"plugin://{FLIX}/?"
FLIX_AVAILABLE = " + ".join(
    f"System.AddonIsEnabled({addon})" for addon in (FLIX, "script.mdm.core", "script.mdm.link")
)
HOME_ROUTES = {
    "continue_watching", "next_episodes", "library_home_list", "search", "recent_searches",
    "movies", "tvshows", "movies_cinemas",
}


def installing_mdm():
    folders, files = xbmcvfs.listdir("addons://downloading/")
    return set(folders + files) & MDM_ADDONS.keys()


def wait_for_updates(*, startup=False):
    monitor = xbmc.Monitor()
    progress = None
    observed = set()
    quiet_since = None
    now = time.monotonic()
    start_check_until = now + (2 if startup else 0)
    deadline = now + 120
    try:
        while not monitor.abortRequested():
            pending = installing_mdm()
            available = xbmc.getCondVisibility(FLIX_AVAILABLE)
            now = time.monotonic()
            if pending:
                quiet_since = None
                observed.update(pending)
                if progress is None:
                    if startup:
                        xbmcgui.Window(10000).setProperty("mdm_widget_mode", "")
                    progress = xbmcgui.DialogProgress()
                    progress.create("Updating MDM add-ons", "Please wait. Kodi is installing updates.")
                names = ", ".join(MDM_ADDONS[addon] for addon in MDM_ADDONS if addon in pending)
                completed = len(observed - pending)
                progress.update(100 * completed // len(observed), f"Kodi is updating {names}…")
            elif available and now >= start_check_until:
                if not observed:
                    return True
                if quiet_since is None:
                    quiet_since = now
                elif now - quiet_since >= 1:
                    return True
            elif now >= start_check_until and not observed:
                return False
            else:
                quiet_since = None
            if now >= deadline or (progress is not None and progress.iscanceled()):
                return False
            if monitor.waitForAbort(0.5):
                return False
        return False
    finally:
        if progress is not None:
            progress.close()


def open_flix(action):
    if not wait_for_updates():
        xbmcgui.Dialog().notification("MDM Flix", "Flix is unavailable. Check Add-ons or try again shortly.")
        return
    sections = {'continue_watching': 5300, 'next_episodes': 5500, 'library_home_list': 5400,
                'movies': 5100, 'movies_cinemas': 5700, 'tvshows': 5200}
    if action in sections and xbmc.getCondVisibility('Skin.HasSetting(device_mdm_artwork)'):
        xbmcgui.Window(10000).setProperty('mdm_home_section_target', str(sections[action]))
        return
    if action in sections:
        slot = {5300:'continue',5500:'next',5400:'my_list',5100:'movie',5700:'cinemas',5200:'tv'}[sections[action]]
        xbmc.executebuiltin(f'RunPlugin({FLIX_URL}action=home_shelf&section={slot})')
        return
    if action == "flix_settings":
        try:
            xbmcaddon.Addon(FLIX).openSettings()
        except RuntimeError:
            xbmcgui.Dialog().notification("MDM Flix", "Flix is unavailable. Try again shortly.")
    elif action in ("library_home_list_choose", "recent_searches", "search"):
        xbmc.executebuiltin(f"RunPlugin({FLIX_URL}action={action})")
    else:
        query = action + ("&input=1" if action == "search" else "")
        xbmc.executebuiltin(f"ActivateWindow(Videos,{FLIX_URL}action={query},return)")


def set_trailer_key():
    window = xbmcgui.Window(10000)
    if xbmc.getCondVisibility("System.Platform.Android"):
        if window.getProperty("mdm_trailer_key"):
            return
        import subprocess

        try:
            model = subprocess.check_output(
                ["/system/bin/getprop", "ro.product.model"], text=True, timeout=1
            ).strip()
        except (OSError, subprocess.SubprocessError, UnicodeError):
            model = ""
        key = "firetv" if re.fullmatch(r"AFT[A-Z0-9]+", model) else "generic"
    else:
        desktop = any(xbmc.getCondVisibility("System.Platform." + platform)
                      for platform in ("Windows", "OSX", "Linux"))
        key = "keyboard" if desktop else "generic"
    window.setProperty("mdm_trailer_key", key)


def repository_shortcut(action):
    enabled = [repo for repo in REPOSITORIES
               if xbmc.getCondVisibility(f"System.AddonIsEnabled({repo})")]
    saved = xbmc.getInfoLabel(f"Skin.String({REPO_SETTING})")
    repo = saved if saved in REPOSITORIES else next(iter(enabled), None)

    if action == "choose_repository":
        options = list(REPOSITORIES)
        labels = [
            f"MDM Repo ({REPOSITORIES[option]})" + ("" if option in enabled else " — unavailable")
            for option in options
        ]
        choice = xbmcgui.Dialog().select(
            "Home repository shortcut", ["Automatic"] + labels,
            preselect=options.index(saved) + 1 if saved in options else 0,
        )
        if 0 <= choice <= len(options):
            saved = options[choice - 1] if choice else "auto"
            xbmc.executebuiltin(f"Skin.SetString({REPO_SETTING},{saved})", True)
            repo = saved if saved in REPOSITORIES else next(iter(enabled), None)

    label = f"MDM Repo ({REPOSITORIES[repo]})" if repo else "MDM Repo"
    xbmcgui.Window(10000).setProperty("mdm_home_repository_label", label)
    if action == "open_repository":
        if repo in enabled:
            xbmc.executebuiltin(f"ActivateWindow(addonbrowser,addons://{repo}/,return)")
        else:
            target = label if repo else "an MDM repository"
            xbmcgui.Dialog().ok("MDM Repo", f"Install or enable {target} in Kodi Add-ons, or change the shortcut in MDM Settings.")
            xbmc.executebuiltin("ActivateWindow(addonbrowser)")


def reset_home_rows():
    window = xbmcgui.Window(10000)
    window.clearProperty('mdm_home_rows_contract')
    window.clearProperty('mdm_rows_ready')
    window.setProperty('mdm_home_reload_revision', str(time.monotonic_ns()))
    for slot in ('continue', 'next', 'my_list', 'movie', 'cinemas', 'tv'):
        window.clearProperty('mdm_home_row_' + slot + '_url')


def run():
    if xbmc.getSkinDir() != "skin.mdm.skin":
        return
    action = sys.argv[1] if len(sys.argv) > 1 else ""
    if action == "refresh_home":
        xbmc.executebuiltin("UpdateAddonRepos()")
        if wait_for_updates(startup=True):
            xbmc.executebuiltin(f"RunPlugin({FLIX_URL}action=mdblist_home_refresh)")
        reset_home_rows()
        xbmc.executebuiltin("ReloadSkin()")
        return
    if action == "theme":
        choose_theme()
        return
    if action.startswith("theme:"):
        apply_theme(action.split(":",1)[1])
        return
    if action == "settings_menu":
        xbmc.executebuiltin("ActivateWindow(1121)")
        return
    if action == "shortcuts":
        options = (
            ("MDM Setup", "RunAddon(script.mdm.conf)"),
            ("Flix settings", "flix_settings"),
            ("Home mode", "choose"),
            ("Manage lists and ratings", "library_home"),
            ("Add-ons", "ActivateWindow(addonbrowser)"),
            ("Kodi settings", "ActivateWindow(settings)"),
            ("Home list shortcut", "library_home_list_choose"),
            ("Colour theme", "theme"),
            ("Home repository shortcut", "choose_repository"),
            ("Open MDM repository", "open_repository"),
            ("Recent searches", "recent_searches"),
            ("Power", "ActivateWindow(shutdownmenu)"),
        )
        choice = xbmcgui.Dialog().select("Settings", [label for label, _ in options])
        if not 0 <= choice < len(options):
            return
        action = options[choice][1]
        if action not in ("choose", "flix_settings", "theme", "choose_repository", "library_home", "library_home_list_choose", "recent_searches", "open_repository"):
            xbmc.executebuiltin(action)
            return
    if action in HOME_ROUTES or action in ("flix_settings", "library_home", "library_home_list_choose"):
        open_flix(action)
        return
    repository_shortcut(action)
    if action in ("choose_repository", "open_repository"):
        return
    if action == "theme":
        choose_theme()
        return
    if ensure_theme():
        return
    set_trailer_key()
    window = xbmcgui.Window(10000)
    if not action:
        if not wait_for_updates(startup=not window.getProperty("mdm_home_started")):
            window.setProperty("mdm_widget_mode", "")
            return
        window.setProperty("mdm_home_started", "1")
        xbmc.executebuiltin(f"RunPlugin({FLIX_URL}action=library_home_list_label)")
    try:
        flix = xbmcaddon.Addon(FLIX)
        # Whitelisted, non-secret mode in the widget URL invalidates cached
        # directory items when the playback preference changes. Metadata still
        # uses the existing Core cache. No source requests occur on home.
        show_voice = (window.getProperty("mdm_trailer_key") == "firetv"
                      and flix.getSetting("device_voice_search") == "true")
        window.setProperty("mdm_show_voice_helper", "true" if show_voice else "")
        mode_key = "autoplay" if flix.getSetting("playback_mode") == "Autoplay" else "select"
        xbmcgui.Window(10000).setProperty("mdm_widget_mode", mode_key)
    except RuntimeError:
        window.clearProperty("mdm_show_voice_helper")
        window.setProperty("mdm_widget_mode", "")
    memory = memory_mb(xbmc.getInfoLabel("System.Memory(total)"))
    try:
        free = shutil.disk_usage(xbmcvfs.translatePath("special://profile/")).free
    except (OSError, ValueError):
        free = None
    try:
        light = xbmcaddon.Addon("plugin.video.mdm.flix").getSetting("device_artwork") == "Light"
    except RuntimeError:
        light = True
    artwork_recommended, _ = recommend(memory, free, light)
    hardware = hardware_facts(xbmc.getCondVisibility('System.Platform.Android'))
    preview_recommended, reason = full_recommendation(memory, free, hardware, light)
    window.setProperty('mdm_device_home_reason', reason)
    window.setProperty('mdm_home_row_limit', '8' if memory is not None and memory < 3500 else '12')
    artwork_recommended = artwork_recommended or preview_recommended
    automatic = ("Full" if preview_recommended else "Balanced") if artwork_recommended else "Basic"
    options = {
        "Auto": "Auto — recommended: " + automatic,
        "Full": "Full — artwork, rows and muted trailer previews",
        "Balanced": "Balanced — artwork and rows",
        "Light": "Light — simpler artwork and rows",
        "Basic": "Basic — menu only",
    }
    mode = xbmc.getInfoLabel("Skin.String(device_mdm_home_mode)")
    if mode == "Artwork":
        mode = "Full" if preview_recommended else "Balanced"
    if mode not in options:
        mode = "Auto"
    if action == "choose":
        modes = list(options)
        choice = xbmcgui.Dialog().select(
            "MDM Home mode", list(options.values()), preselect=modes.index(mode),
        )
        if not 0 <= choice < len(modes):
            return
        mode = modes[choice]
        xbmc.executebuiltin(f"Skin.SetString(device_mdm_home_mode,{mode})", True)
    # Do not reload underneath Kodi's "keep this skin?" confirmation or another
    # modal dialog. If it remains open, this home visit stays in its current mode.
    monitor = xbmc.Monitor()
    for _ in range(200):
        if not xbmc.getCondVisibility("System.HasActiveModalDialog"):
            break
        if monitor.waitForAbort(0.1):
            return
    else:
        return
    effective = automatic if mode == "Auto" else mode
    desired = effective != "Basic"
    window = xbmcgui.Window(10000)
    window.setProperty("mdm_home_mode", effective)
    window.setProperty("mdm_preview_enabled", "true" if effective == "Full" else "false")
    flags = {"device_mdm_artwork": desired, "device_mdm_cinema": effective == "Full"}
    changed = [key for key, enabled in flags.items()
               if bool(xbmc.getCondVisibility(f"Skin.HasSetting({key})")) != enabled]
    if changed:
        for key in changed:
            command = "Skin.SetBool" if flags[key] else "Skin.Reset"
            xbmc.executebuiltin(f"{command}({key})", True)
        # Includes are chosen on load. One reload after both flags settle keeps
        # Basic -> Full and Full -> Basic from flashing through an interim UI.
        for _ in range(10):
            if all(bool(xbmc.getCondVisibility(f"Skin.HasSetting({key})")) == value
                   for key, value in flags.items()):
                reset_home_rows()
                xbmc.executebuiltin("ReloadSkin()")
                return
            if monitor.waitForAbort(0.05):
                return

    # Flix's existing service owns the serial directory queue; no extra thread.
    if effective != 'Basic':
        window.setProperty('mdm_home_rows_contract', '2')

    if (not action and not xbmc.getCondVisibility("Player.HasMedia")
            and not xbmc.getCondVisibility("Skin.HasSetting(device_mdm_theme_setup)")):
        xbmc.executebuiltin("Skin.SetBool(device_mdm_theme_setup)", True)
        choose_theme()


if __name__ == "__main__":
    run()

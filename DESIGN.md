# MDM cinema design system

Direction: hero-led streaming TV, low-light viewing, remote-first navigation.
The UI/UX Pro Max cinema query matched a hero-centric OLED entertainment style.
TV layout and native controls are adapted for Kodi, not its web landing-page
recommendations. Existing Noto Sans is retained with readable regular weight.

Default: Midnight Amethyst, chosen by Lewis. Background #0B0A10, surface
#18151F, raised #26212F, Flix purple #8754CF, muted text #BBB5C8. White is
#F5F3F8. Themes provide every semantic token; component colours never depend
on an old home-only accent. Focus uses a white card outline or purple button
fill and readable white text. Never rely on purple alone to identify a card.

Layout is 1920x1080 logical coordinates with remote-safe gutters. Home rails
retain IDs 5300, 5500, 5400, 5700, 5100, 5200 for progress and previews. Full follows the supplied Netflix screenshot: a top menu, 538x297 selected
landscape artwork beside 178x297 posters, an accent progress line, and 23px
season/episode/title and time-left labels. A clipped native vertical grouplist
keeps row headings inside the focus bounds. Empty rails collapse, loading rails
reserve their space. Existing nearest nonempty-row navigation is retained.
Card bounds remain stable during focus. Navigation uses 180–200ms sine motion;
Reduce motion uses final positions without interpolation. No shadows or blur
filters, new service, scraping or eager trailer preloading are introduced. The existing
artwork worker looks up only the settled focused title wordmark, caches it, and
checks identity again before publishing a result; missing wordmarks fall back
to readable text. No resume position is changed by the presentation layer.

Global surfaces and native control IDs are shared across settings, dialogs,
keyboards, browse views, addon info, PVR, games and player settings. New MDM
settings and appearance windows have explicit remote focus loops and Back
returns through Kodi's window history. The native Kodi settings screen retains
all destinations. License and upstream attribution remain in the package.

Verification: parse every XML, preserve native dialog control IDs, theme text
contrast >=4.5:1, all combinations of six empty/nonempty home rails, theme
failure/retry and startup migration, actual Kodi window loading and colour
selection. Hardware performance and visual acceptance still need device tests.

# Changelog

## Unreleased

## 0.20.4 - 2026-12-14

- Keep Unwatched from skipping movies if you open search while marking a movie watched.
- Jump directly to a letter in title-sorted movie and TV libraries without loading the preceding pages.
  A slow Page Up won't undo a newer selection or pane switch.
- Open a selected server movie directly in Plex Web or copy its token-free link from Details, including over SSH.
- Show the updated playlist name immediately after renaming it.
- Keep removed playlist entries from reappearing when a playlist is reopened or refreshed.

## 0.18.0 - 2026-12-11

- Browse Unwatched in movie libraries, with search and paging scoped to the active Plex profile's unwatched movies.
- Keep the details pane in sync after a playlist is renamed.
- Keep loaded pages, nearby focus, and other bulk selections when marking an item watched in Continue Watching.

## 0.17.37 - 2026-11-30

- Preserve pagination in other views when a playlist deletion finishes in the background.
- Keep Settings and other views open when adding to or creating a playlist finishes in the background.

## 0.17.36 - 2026-11-24

- Honor inherited tmux passthrough settings for Kitty artwork, including pane overrides.
- Use portable block artwork over SSH for both Auto and Kitty, and show the fallback in Settings.

## 0.17.33 - 2026-10-08

- Reload cached Kitty posters after their terminal image IDs are retired,
  preventing blank or incorrect artwork during long browsing sessions.
- Wrapped explicit Kitty artwork commands for tmux passthrough and fall back to
  block art when the current pane's passthrough setting is disabled or cannot
  be checked. Auto mode keeps block art in tmux and Herdr even when outer
  terminal identity variables are inherited.
- Show the effective artwork renderer and tmux/Herdr requirements in Settings.

## 0.17.31 - 2026-10-01

- Corrected Continue Watching pagination after removals so the next unloaded
  item is not skipped, and kept Load more available after removing the last
  loaded item.
- Discarded late watched-state and Continue Watching refresh results after
  navigation, Back, or opening an overlay.
- Prevented delayed playlist removals from hiding shared media in another
  playlist or decrementing counts more than once.
- Kept delayed playlist renames attached to the original playlist and preserved
  the user's current playlist, selection, or open rename prompt.
- Kept Settings, Help, and pickers open when post-playback refreshes finish,
  while refreshing the underlying browse data for the return to browsing.
- Prevented concurrent browse refreshes and page loads from discarding newly
  loaded pages, restoring removed entries, or applying stale page offsets.
- Scoped audio and subtitle selection to the played media version and its first
  part, preventing missing tracks from selecting invalid mpv track numbers.
- Escaped control characters in saved configuration strings so profile names
  and preferences cannot produce unreadable TOML.
- Kept profile switches on the saved Plex server when another server reuses its
  previous connection URL.
- Added an upstream Nix flake for direct Linux installs while retaining PyPI,
  Homebrew, and AUR distribution.

## 0.17.29 - 2026-08-24

- Marked naturally completed mpv movies and episodes watched in Plex instead of
  leaving their last sampled position at 99% in Continue Watching.
- Prevented background detail refreshes from cancelling watched-state updates.

## 0.17.26 - 2026-08-03

- Restored native artwork in Ghostty by using the Kitty protocol's regular-file
  transfer mode for app-managed cache files.
- Isolated async navigation workers from unrelated exclusive background
  refreshes so pickers and child views are not cancelled mid-open.

## 0.17.24 - 2026-07-31

- Scoped paged current-view search to its active library and reported
  incomplete non-library views as unavailable instead of querying a stale
  sidebar library.
- Invalidated in-flight live searches when their query is cleared so delayed
  results cannot reopen the cleared search.
- Prevented invalid artwork responses from poisoning the persistent image cache.
- Preserved immediate-parent Back navigation after opening an empty child.
- Routed hosted Live TV guide pagination through the guide service.
- Omitted DRM-protected channels from hosted Live TV pages, categories, and
  channel counts.
- Preserved hidden-library and library-order settings independently for each
  connected Plex server.
- Isolated online VOD metadata reloads from the shared Plex provider connection.
- Cleared stale managed-profile labels after choosing a server during relogin.
- Read complete matching mpv IPC replies across fragmented and interleaved
  newline-delimited messages.
- Preserved contextual action hints when background artwork finishes rendering.
- Applied Plex Discover movie/show filters before the upstream result limit and
  migrated the unsupported `all` filter to Movies & Shows.
- Returned concise text or JSON errors when CLI status and diagnostics cannot
  parse the config file.
- Inferred or validated release bump markers when staging an explicit version.
- Discarded stale async browse and picker results after newer navigation,
  selection changes, overlays, or Back actions.
- Kept Plex Home profile switching on the selected server when its URL changes.
- Played every ordered part of split Plex media as one continuous mpv timeline
  and reported unsupported multipart transcode or sidecar-subtitle playback
  before launch.
- Made Kitty derived-image identities collision-safe and included their files in
  artwork cache pruning.
- Kept delayed post-playback refreshes from replacing another library's rows.
- Restricted Plex config and debug-log files to the current user and repaired
  overly broad existing POSIX permissions when those files are used.
- Required standalone PR-title tokens for version and publishing markers so
  marker-like words cannot create tags or releases.

## 0.17.1 - 2026-07-24

- Added a `V` Play Version picker for movies and episodes with multiple Plex
  media files, including resolution, bitrate, container, and filename labels.

## 0.16.17 - 2026-07-10

- Preserved Discover provider launch results after the restored browse list
  finishes repainting so manual URLs are not replaced by generic media hints.
- Bounded debug logging to a 1 MiB active file plus one rotated backup and
  tailed recent entries without loading the whole log into memory.
- Reported browser launch failures for Discover availability links and kept the
  provider URL visible so it can be opened manually.
- Cleared stopped player state when launching replacement playback fails so the
  replacement error remains visible and playback controls report nothing active.
- Preserved paging metadata for category and capped online child views so
  additional media can be loaded without truncating fully loaded containers.
- Made CLI helper failures return concise errors without tracebacks, including
  a predictable JSON error object when `--json` is requested.
- Kept malformed configuration startup recoverable through Settings/relogin and
  made preference changes commit in memory only after saving succeeds.
- Fixed login and Plex Home profile switching when the same server advertises
  otherwise-equal connections with implicit and explicit ports.
- Fixed Back navigation after Plex-backed searches so the active browse state
  matches the library rows restored on screen.

## 0.16.8 - 2026-07-06

- Disabled mpv TLS certificate verification only for Plex Direct `*.plex.direct`
  stream URLs so Sequoia Homebrew mpv builds can open direct-play media instead
  of failing with FFmpeg TLS errors.

## 0.16.7 - 2026-07-06

- Removed the nonessential mpv `--focus-on=all` flag from external playback so
  older packaged mpv builds do not fail before opening media.

## 0.16.6 - 2026-07-06

- Captured mpv stdout together with stderr for external playback so immediate
  launch failures log their fatal message instead of only an exit status.

## 0.16.5 - 2026-07-06

- Removed mpv's `--no-terminal` flag from external playback so stderr remains
  available in debug logs while stdin/stdout/stderr stay detached from the TUI.

## 0.16.4 - 2026-07-06

- Improved mpv playback debug logging so immediate external-player exits record
  mpv stderr and non-zero exit status while keeping redacted command lines
  readable.

## 0.16.3 - 2026-07-06

- Pinned Homebrew bottle publishing to macOS 15 so Sequoia Apple Silicon
  installs can pour a bottle instead of falling back to Pillow source builds.
- Clarified that graphical artwork is supported through Kitty/Ghostty only;
  iTerm2 and WezTerm use block artwork, and Auto ignores stale Kitty
  environment variables in other terminals.

## 0.16.1 - 2026-07-04

- Added a hosted Live TV category picker with an All Channels option so dense
  Plex-hosted, non-DRM channel lists can be narrowed by Plex-provided categories
  before opening channel rows.
- Made hosted Live TV channel pagination explicit with PageUp/PageDown,
  Ctrl+U/Ctrl+D, and Live TV-specific `[`/`]` paging, plus channel-specific
  load-more and loading feedback.

## 0.15.12 - 2026-07-03

- Fixed Auto playback so local media uses the direct Plex part URL instead of
  falling back to Plex's stream-transcode URL negotiation.
- Loaded more initial hosted Live TV guide rows so the current program can open
  with upcoming programs visible below it.
- Polished hosted Live TV details so channel rows expose current progress and
  remaining time while compact time ranges stay intact before lower-priority
  next-program text.
- Made hosted Live TV channel rows more scannable by showing enriched Now/Next
  guide context on a second row when available.
- Fixed Plex Discover provider 502 failures so they show a concise retry
  message instead of raw provider HTML or misleading relogin guidance.
- Added per-library Recently Added browsing from the library browse-mode menu.
- Added background now/next enrichment for hosted Live TV channel rows and
  details when guide data is available.
- Fixed Continue Watching deduplication for the same episode returned with
  different wrapper keys.
- Kept compact Settings numeric rows selected when Left/Right adjustment reaches
  a minimum or maximum value.
- Allowed playback from the current Live TV guide program by routing it through
  the selected channel stream.
- Fixed hosted Live TV guides so the currently airing program appears before
  upcoming programs.
- Reordered Live TV channel and guide-program details so schedule, summary, and
  actions appear before compact technical metadata.
- Aligned Live TV channel and guide help/status hints with the actions each
  context actually supports.
- Made the default sidebar library-first while keeping Discover, On Plex, and
  Live TV discoverable through a Plex Services entry point and Settings toggles
  that use clear Hidden/Shown sidebar visibility wording.
- Polished hosted Live TV channel and guide rows so they read as compact
  channel/status and schedule rows instead of repeating generic media labels.
- Added a hosted-only Live TV guide view from Live TV channels, showing
  selected-channel program rows from Plex's hosted EPG provider.
- Added a separate Live TV sidebar toggle so hosted Live TV can be hidden
  without hiding On Plex Movies & Shows.
- Added the internal Plex-hosted Live TV channel service model for listing
  account-region EPG channels, signing HLS part URLs, and rejecting DRM-marked
  channels before future playback UI work.
- Added a Live TV sidebar row for browsing hosted Live TV channels and
  launching non-DRM channel streams through the existing mpv playback flow.

## 0.14.2 - 2026-06-29

- Added `b` / `B` shortcuts to open the selected TV episode's season or show
  so Continue Watching episodes can jump back to neighboring episode context.
- Fixed replayed watched items so new Plex progress offsets show partial
  progress instead of staying at 100%.
- Fixed Continue Watching so wrapped Plex hub items resolve to playable media,
  missing endpoint entries are retained, client ordering is preserved, and
  marking an episode watched refreshes to the next episode.
- Added explicit terminal playback output choices for Kitty graphics, Sixel,
  TCT text video, and DRM console playback while keeping Auto on Kitty/TCT,
  reduced the default terminal-video frame payload, and defaulted terminal
  playback to a low Plex transcode for smoother playback.
- Fixed Start Over from the resume picker so it launches playback instead of
  reopening the picker for resumable media.
- Invalidated grid artwork after terminal playback exits so the media browser
  retransmits poster art instead of returning to a mostly blank grid.
- Auto-select the next TV episode when Continue Watching refreshes after
  playback completion.
- Added compact sidebar row markers so Continue Watching, Playlists, Discover,
  On Plex, and library rows scan consistently with the rest of the TUI.
- Quieted Details pane technical rows for non-playable containers and only show
  the resume shortcut when selected media has saved progress.
- Kept Plex Home protected-profile switch failures generic and actionable so
  rejected PIN attempts do not expose raw Plex auth details.
- Refined the repository documentation path after the README refresh, including
  calmer screenshot captions, a clearer docs index, and title-only semver bump
  detection to prevent explanatory PR body text from creating tags.
- Refreshed the public README presentation around the current three-pane visual
  language, moved detailed usage into a dedicated user guide, and added
  contributor, docs-index, and architecture guidance.

## 0.13.6 - 2026-06-27

- Saved the active Plex Home profile name after profile switches and surfaced it
  in Settings so startup restore state is visible without exposing tokens.
- Fixed grid artwork after profile switching so stale cached-page markers do
  not block posters from repainting, and ignored stale profile-list results
  after a switch starts.
- Clarified that active playback controls only work while plex-tui has focus,
  moved forward seek from `f` to `.` to avoid mpv's fullscreen key, and removed
  duplicate playback control hints from the footer.

## 0.13.3 - 2026-06-26

- Fixed current-library search so submitted `/` searches query Plex when the
  loaded page is incomplete, instead of only matching items already scrolled
  into the view.

## 0.13.2 - 2026-06-26

- Added built-in mpv network/cache options to reduce startup buffering for
  larger Plex streams.
- Added an `o` optimized playback shortcut that requests a Plex transcode for
  slow-starting media without changing the default direct-play behavior.

## 0.13.1 - 2026-06-26

- Fixed release packaging so package metadata can be republished with a version
  that matches the release tag, and gave Homebrew more time for PyPI indexing.

## 0.12.12 - 2026-06-26

- Reworked the Details pane into a quieter media-case style layout that leads
  with title, editorial facts, playback actions, and summary before catalog and
  technical stream information.
- Quieted the overall app composition by reducing pane-title chrome and letting
  unselected grid cards recede behind the selected media card.
- Softened the Libraries pane when focus is in the media grid so it reads more
  like orientation than the active browsing surface.
- Refined focus ownership so the Libraries pane marks location without keeping
  an active row when Media or Details owns focus.
- Fixed slow Discover/search submissions so the hidden search input no longer
  traps normal shortcuts like Escape or resume.
- Fixed external mpv playback so the video window opens immediately while
  plex-tui stays running.
- Fixed cached grid artwork so changing card density does not reuse images
  rendered for the previous poster size.
- Fixed left/right arrow handling so focused panes keep ownership instead of
  letting media-grid movement leak across the interface.
- Changed Tab focus to switch between Libraries and Media only, with Details
  available directly through `d`.
- Tuned grid interaction hierarchy so selected cards carry action/progress
  context while pane borders recede when unfocused.
- Subdued inactive-pane row highlights so focus remains clearer while
  preserving stable grid card geometry.
- Fixed Plex Home profile switching to prefer profile-specific server resource
  tokens, falling back to the switched account token only when Plex does not
  advertise reachable server resources for that profile.
- Fixed Continue Watching to load from Plex's profile-aware home continue hub
  instead of broader server-level On Deck and Continue Watching endpoints.
- Added Settings-based Plex Home profile switching with PIN prompts for
  protected profiles.
- Clarified in-app library management by showing hidden-library counts and
  disambiguating duplicate library names in Settings.
- Added a security policy for private vulnerability reporting, supported
  versions, and security-sensitive project areas.

## 0.12.7 - 2026-06-22

- Added a Discover alternate action to browse Plex Movies & Shows VOD hubs
  directly from the TUI, so Plex-hosted free titles can use the normal playback
  flow when Plex exposes stream URLs.
- Added a visible On Plex sidebar row for the same VOD hub browsing path.
- Added a separate Settings/config toggle for the On Plex sidebar row.
- Fixed opening Plex-hosted VOD hubs whose child URLs are returned as relative
  `/hubs/...` paths.
- Avoided per-row watched-progress reloads while rendering Plex-hosted online
  metadata lists.
- Limited Plex-hosted VOD hub child fetches to the configured page size and
  logged child-load timings, including when Plex returns more items than
  requested.
- Changed playback shortcuts on non-playable hub items to open their child
  items instead of stopping at a "not directly playable" status.
- Fixed Plex-hosted online movie playback to prefer the media part URL instead
  of a metadata-provider transcode URL that mpv can reject.
- Resolved Plex-hosted playback URLs through the VOD provider host and hydrated
  online episodes there, fixing playable movie failures and episode playback
  crashes from On Plex hubs.
- Reported unavailable Plex-hosted VOD episodes cleanly when Plex lists them
  but does not provide a stream external players can play.
- Detected Plex-hosted DRM-protected VOD playlists before launching mpv, so
  those items show the unavailable-playback view instead of appearing to play
  with no window or audio.
- Clarified On Plex detail-pane and README language so Plex-listed online
  titles are not promised as playable until playback confirms a usable stream.
- Stopped probing child items when opening playable media, avoiding Plex-hosted
  provider `/children` 404s before playback.
- Skipped external subtitle URL attachment for Plex-hosted online metadata
  playback so mpv can try the HLS stream directly.
- Logged external mpv stderr to the debug log and avoided full-screen Plex
  errors when Plex-hosted show child loading returns provider 404s.
- Loaded Plex-hosted show and season children through the working key-based
  online metadata `/children` endpoint.

## 0.12.4 - 2026-06-22

- Added Settings toggles to hide or show the Playlists and Discover sidebar
  entrypoints.
- Fixed Discover artwork for external Plex metadata image URLs, stable grid
  selection for Discover results, missing-availability selection hangs, and
  clarified Discover availability details.
- Changed startup to open Continue Watching by default instead of the first
  visible library.
- Added a Discover result-type preference and CLI option, defaulting searches
  to Movies & Shows while still allowing Movies, Shows, or All results.
- Improved Discover availability labels so result rows and provider picks show
  provider counts, offer types, and clearer no-availability states.
- Improved Discover title searches so exact movie/show title matches suppress
  obvious adjacent-title noise when Plex returns it.
- Added a default-on start-over prompt for resumable media so `p` asks whether
  to resume or start from the beginning, with a Settings toggle to disable it.
- Refreshed Continue Watching after marking an episode watched so Plex can
  surface the next episode when available.

## 0.11.1 - 2026-06-22

- Added a TUI Discover entrypoint for searching Plex Discover and opening
  provider availability links from movie/show results.
- Added `plex-tui discover-open` to open a selected Plex Discover availability
  URL in the browser.
- Added a read-only `plex-tui discover` CLI command for searching Plex Discover
  and free streaming availability with the saved account token.
- Removed the `requests` runtime dependency by using Python's standard library
  for Plex server reachability checks.

## 0.7.1 - 2026-06-21

- Expanded playlist management with a top-level Playlists entrypoint, bulk
  item selection for playlist add/remove actions, playlist rename/delete
  actions, richer playlist details, and playlist-specific Backspace/Delete
  hints while browsing playlist contents.
- Added opt-in experimental terminal playback through mpv's terminal video
  outputs. External mpv windows remain the default, while terminal playback
  prefers Kitty/Ghostty graphics, falls back to TCT text video, suspends the
  TUI, offers Smooth/Balanced/Sharp terminal video profiles, and is positioned
  as a novelty experiment rather than a replacement for external mpv playback.

## 0.5.0 - 2026-06-20

- Added compact watched-progress indicators to media rows, grid cards, browse
  status, and details so partially watched movies and episodes show how far
  along they are.
- Added live fuzzy search for the loaded current view, so `/` narrows results
  as you type and can match typos, acronyms, titles, and subtitles without
  making another Plex request.
- Added read-only CLI commands for checking app status, listing libraries,
  Continue Watching items, and Plex search results, with optional JSON output
  for scripts.
- Added Settings controls for reordering Plex libraries in the sidebar while
  preserving existing library visibility toggles.
- Added active `mpv` playback controls for pause/resume and short seek
  backward/forward actions from inside the TUI.
- Fixed app theme changes so pane chrome, status, playback footer, and active
  rows use Textual theme colors instead of a fixed custom palette.

## 0.4.13 - 2026-06-20

- Polished pane focus styling so sidebar, media, and details panes share a
  consistent focused border, title treatment, and compact focus marker.
- Made container-only grid views such as Recommended use wider navigation cards
  with two-line titles so hub and collection names are easier to read.
- Hardened Kitty artwork transmission to reduce visible graphics payload text
  leaking into the TUI during artwork refreshes.
- Improved details, Settings, list, and grid metadata rhythm with aligned
  detail rows, scannable Settings sections, and shared media metadata labels.
- Added intentional loading, empty, and Plex error states, and reused browse
  mode glyphs in the library menu for clearer wayfinding.
- Refreshed README screenshots for the current grid, list, browse-mode,
  collection-card, and block-renderer views.
- Aligned pane borders, focused pane titles, active list rows, and selected
  grid-card text around a shared visual-state palette.

## 0.4.9 - 2026-06-19

- Improved playlist-management discoverability in the details pane, Help view,
  and README usage docs.
- Fixed a crash when selecting playlist container cards whose PlexAPI objects
  do not expose media stream parts.

## 0.4.7 - 2026-06-19

- Added playlist management for creating playlists from selected media, adding
  selected media to existing playlists, and removing items from playlist views.
- Added intentional collection-card artwork for hub, playlist, category, and
  other container grid cards, with geometric glyphs and roomier spacing for
  all-container grids such as Recommended.

## 0.4.4 - 2026-06-18

- Added a keyboard action to mark the selected playable Plex item watched or
  unwatched from the browse view.
- Added Plex library Categories browsing, visible movie-edition variants, and
  live mpv audio/subtitle switching when the active playback exposes matching
  tracks.
- Made library rows open the full Library view by default, with Space opening
  the browse-mode menu as the alternate action, and added a Settings option to
  swap those actions.
- Added a Backspace/Delete Continue Watching removal action for selected items
  in the Continue Watching view.
- Improved episode readability by showing show, season, and episode context in
  episode rows and directly under the episode title in details.

## 0.4.3 - 2026-06-18

- Made the default `mpv` window open with `--autofit=80%`, keeping custom
  Settings overrides for exact pixel sizes or other percentage presets, and
  made the old `1280x720` preset cycle back to Default.
- Added Homebrew bottle publishing to the post-release tap automation so macOS
  installs can pour a prebuilt `plex-tui` virtualenv instead of rebuilding
  Python resources from source, with bounded verbose CI diagnostics for bottle
  builds.
- Documented that Homebrew bottles are published for Apple Silicon macOS, while
  Intel macOS remains supported through Homebrew's source-build path.

## 0.4.2 - 2026-06-18

- Prefer episode stills and season posters for TV artwork while keeping show art
  as the fallback.

## 0.4.1 - 2026-06-18

- Let explicit `artwork_renderer = "kitty"` try Kitty graphics even when
  Kitty-specific environment variables are absent, and let `auto` enable the
  Kitty graphics path in Ghostty.

## 0.4.0 - 2026-06-17

- Added native Kitty poster artwork via Unicode placeholders for terminals that
  advertise Kitty graphics support, with higher-resolution native image fetches
  and block art kept as the fallback.

## 0.3.43 - 2026-06-16

- Kept the footer command bar focused on core actions while leaving the full
  keyboard reference discoverable from Help.

## 0.3.41 - 2026-06-16

- Fixed Plex-transcoded resume playback by passing the resume offset into the
  Plex stream request instead of relying only on mpv seeking.
- Split playback controls so `p` starts selected media from the beginning and
  `r` resumes from the saved Plex position when available.

## 0.3.39 - 2026-06-16

- Fixed playback resume so videos launched from in-progress rows start at the
  displayed Plex resume position even when full metadata reloads omit it.
- Made post-release Homebrew publishing wait for PyPI package availability before
  resolving formula resources.

## 0.3.37 - 2026-06-15

- Fell back to direct Plex root checks during browser login when PlexAPI's
  resource connection probe rejects URLs that are reachable from the machine.

## 0.3.35 - 2026-06-15

- Documented Homebrew 6 tap trust requirements for installing from the
  `so1omon563/plex-tui` tap.
- Verified Plex server reachability during browser login before saving a server
  URL, so first-run auth no longer offers endpoints that cannot be reached from
  the current machine.

## 0.3.31 - 2026-06-15

- Polished media type labels so list and grid rows describe Plex media kinds
  more clearly.
- Improved first-run Plex server selection by preferring usable local/private
  connection URLs, labeling connection types, marking the recommended endpoint,
  and adding relogin recovery guidance for unreachable saved URLs.

## 0.3.28 - 2026-06-13

- Added a DOX-aligned project agent model and documented repository operating
  guidance for future work.
- Added Plex integration research notes for library, collection, playlist, and
  richer metadata opportunities.
- Added Continue Watching as a first-class library entrypoint and selective
  library visibility controls.
- Restored browsable library submenus and added UI regression coverage for
  library tree navigation.
- Added paged alphabet navigation jumps for loaded media lists and grids.
- Added explicit playback quality controls for auto/direct-default playback
  versus forced Plex transcode quality presets.

## 0.3.20 - 2026-06-13

- Polished grid and details layout so poster placeholders, card text, long
  titles, facts, summaries, and detail rows fit their panes more consistently.
- Simplified Settings list scanning with compact action badges, plain section
  headers, indented value rows, and numeric ranges kept in the detail pane.
- Clarified focused-row status hints with context prefixes such as `Media:`,
  `Grid:`, and `Settings:`.
- Improved dense detail sections by wrapping metadata and preference rows,
  showing audio/subtitle stream counts, and limiting long stream lists with a
  clear remaining-count line.
- Added explicit details-pane playback readiness actions for playable items and
  openable container items.

## 0.3.14 - 2026-06-13

- Validated the fully automatic release path after fixing post-release
  packaging guards.
- Resolved post-release package guard checks so workflow-triggered packaging
  jobs compare release tags against squash merge commits instead of PR head
  commits.

## 0.3.12 - 2026-06-12

- Added release workflow guards so tag-only patch bumps do not republish the
  latest GitHub Release through Homebrew or AUR automation.
- Limited publish markers to PR titles so release examples in PR bodies do not
  accidentally create GitHub Releases.
- Protected `main` in the app and Homebrew tap repositories while keeping
  automation PRs mergeable without manual approval.
- Documented protected release automation, packaging dry-runs, and default
  semver bump expectations for future PRs.

## 0.3.6 - 2026-06-12

- Polished grid cards so poster placeholders, cached artwork, titles,
  subtitles, and selected status align more evenly in the media pane.
- Improved the details pane hierarchy with clearer playback readiness,
  explicit empty metadata/stream states, tighter preference rows, and wrapped
  summaries.
- Improved Settings detail feedback with consistent controls guidance, clearer
  armed-confirmation text, and more useful saved-setting summaries.
- Polished playback diagnostics with clearer active playback status, structured
  playback error details, and more direct debug-log follow-up guidance.
- Added shieldcn.dev README badges for CI, release, PyPI, AUR, Homebrew tap,
  and license status.
- Documented release-prep guidance for fetching origin tags before deciding the
  next release version.

## 0.3.0 - 2026-06-12

- Added `plex-tui --diagnostics` for collecting environment and playback setup details.
- Added PR-merge version tagging, GitHub Release creation, and PyPI publishing workflow automation.
- Added a local release workflow and version metadata verification target.
- Added targeted playback troubleshooting hints for common `mpv` and Plex stream failures.
- Added a compact active-playback footer while media is playing.
- Simplified Settings rows into inline controls for numeric values, toggles, and option cycling.
- Tuned grid density geometry and stabilized unloaded poster placeholders.
- Added explicit Kitty renderer fallback diagnostics while native images remain disabled inside Textual.

## 0.2.1 - 2026-06-11

- Added GitHub Actions CI and PyPI Trusted Publishing workflow scaffolding.
- Added a manual TestPyPI Trusted Publishing workflow.
- Published `plex-tui` to PyPI and updated install documentation.
- Published the Homebrew tap and updated install documentation.
- Added Arch package validation workflow scaffolding.
- Published the Arch AUR package and updated install documentation.
- Added Arch AUR packaging files and Homebrew packaging notes.
- Refreshed documentation for current install, packaging, and release workflows.
- Added a Settings diagnostics action for recent `debug.log` output and playback error details with log context.
- Clarified Settings rows with action-type tags and per-row detail-pane guidance.
- Improved grid browsing smoothness by debouncing detail reloads, throttling artwork prefetch, and avoiding cached-artwork rendering during selection redraws.
- Made grid detail reloads idle-aware so rapid selection movement no longer starts stale Plex reload workers.
- Made grid artwork appear progressively as each card renders and added stronger focused-pane styling.
- Added an explicit `[FOCUS]` marker to the active pane title.
- Kept focus markers in sync when using Tab navigation and refocused the visible browser after list/grid view changes.
- Made Tab navigation cycle explicitly through Libraries, Media, and Details panes.
- Added a short idle debounce for list detail reloads to reduce detail-pane churn during fast row movement.
- Increased the list detail debounce to further reduce repeated artwork loads during row navigation.
- Split detail text refresh from detail artwork loading so artwork waits for a longer stable selection window.

## 0.2.0 - 2026-06-11

- Improved README structure and expanded the post-0.1.0 roadmap.
- Grouped the Settings screen into account, stream, playback, artwork, browsing, and diagnostics sections.
- Added direct Settings input for custom `mpv` window sizes.
- Added direct Settings input for custom page size and auto-load threshold values.
- Added confirmation for destructive Settings preference clears.
- Replaced the heavy selected grid-card border with a quieter marker/footer treatment.
- Added configurable compact, comfortable, and large grid density modes.
- Kept Settings open after value changes and added clearer changed-value feedback.
- Preserved Settings row highlighting after opening Settings and changing values.
- Added README screenshots for grid and list views.
- Clarified README install instructions for `main` versus tagged releases.
- Improved active playback status, details-pane playback context, and abnormal `mpv` exit diagnostics.

## 0.1.0 - 2026-06-11

- Added Plex PIN login and server selection.
- Added library browsing with paged loading and automatic loading near the end of the list.
- Added current-library search with paged results and bounded global search.
- Added playback through `mpv` with Plex resume and progress reporting.
- Added audio and subtitle pickers with saved language preferences.
- Added support for external subtitles and embedded PGS/VOBSUB subtitle playback.
- Added media details for metadata, audio tracks, subtitle tracks, and saved stream preferences.
- Added settings actions for reload, relogin, and audio/subtitle preference management.
- Added settings actions for page size, auto-load threshold, mpv window sizing, and debug log visibility.
- Added playback diagnostics with token-redacted `debug.log` output.
- Added development workflow targets, smoke checks, and Linux/macOS setup documentation.
- Added release checklist and packaging option documentation.
- Added CLI flags for version, config/debug paths, and smoke checks.
- Added configurable page size and auto-load threshold for browsing performance.
- Added grid page navigation, richer grid status text, and adjacent-page artwork prefetching.

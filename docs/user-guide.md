# User Guide

Use this after the README when you want to configure plex-tui, understand the
keyboard model, or collect diagnostics. It assumes you are comfortable with a
terminal and package managers.

## Requirements

- Python 3.11 or newer.
- `mpv` available on `PATH`.
- A Plex account and reachable Plex server.

PyPI and GitHub installs expect `mpv` to already be available:

```bash
# macOS
brew install mpv

# Debian / Ubuntu
sudo apt install mpv

# Fedora
sudo dnf install mpv

# Arch Linux / Manjaro
sudo pacman -S mpv
```

## First Run And Configuration

On first run, plex-tui starts a Plex browser login and asks which server
connection to save. If a browser cannot be opened, use the login URL shown in
the terminal.

The login flow writes a config file with the selected server URL and token. Use
Settings or `plex-tui --config-path` to find the active file.

If your Plex server has multiple libraries with the same name, use Settings to
hide or reorder individual sidebar libraries. Duplicate library names show their
type and Plex key in Settings so each row is identifiable.

Use Settings to switch Plex Home profiles after login. Protected profiles prompt
for their PIN before reconnecting with that profile's server and account tokens.

Minimal manual config:

```toml
base_url = "http://127.0.0.1:32400"
token = "your-plex-token"
```

Environment variables also work:

```bash
export PLEX_TUI_BASE_URL="http://127.0.0.1:32400"
export PLEX_TUI_TOKEN="your-plex-token"
```

See [`config.example.toml`](../config.example.toml) for optional settings.

## Command-Line Helpers

Launch `plex-tui` with no command for the interactive browser. Read-only helpers
are available for quick checks and scripts:

```bash
plex-tui --version
plex-tui --config-path
plex-tui --debug-log-path
plex-tui --diagnostics
plex-tui --smoke
plex-tui status
plex-tui status --json
plex-tui libraries
plex-tui continue-watching --limit 5
plex-tui search "blade runner"
plex-tui search "alien" --library Movies --json
plex-tui discover "matrix" --limit 5 --media-type movie
plex-tui discover-open "matrix" --index 3 --service-index 1
```

Helper commands return exit code 2 when Plex is unavailable or a request
fails. Normal output mode writes a concise `plex-tui: ...` message to stderr;
`--json` writes a parseable `{"error": "..."}` object to stdout instead.

`discover-open` opens a selected Plex Discover availability URL in your
browser. In the TUI, enable Discover or On Plex in Settings to browse
Plex Discover and Plex Movies & Shows VOD hubs. Enable Live TV to browse
Plex-hosted, non-DRM Live TV categories, including All Channels. Press Enter on
a hosted Live TV channel to inspect that channel's hosted guide programs; press
`p` to start playback when the channel is playable.

The guide view is hosted-only. It uses Plex's free Live TV EPG provider and does
not inspect local DVR tuners, DVR channels, or `/livetv/*` server guide
endpoints.

Some On Plex titles and Live TV channels are listed by Plex but cannot be
played through external players such as `mpv`. plex-tui marks those items
unavailable when Plex does not provide a playable stream, including protected
streams that Plex's own clients may handle differently. Plex Web may show
Widevine-protected Live TV channels, such as DRM-capable category rows, that
plex-tui intentionally omits from the hosted Live TV channel list.

## Unwatched Movies

Highlight a movie library, press `Space`, and choose **Unwatched**. If you
swapped the library actions in Settings, use `Enter` instead. Plex filters the
library for the active profile before paging, so you don't need to load the
whole library first.

Use `/` to search unwatched movies in that library or `g` to search all
libraries. Marking a movie watched with `w` removes it from Unwatched.
`Esc` takes you back from search results to Unwatched, then to the library menu.

## Playback

Playback is launched through `mpv`. By default, plex-tui opens an external mpv
window so the TUI can keep showing playback status and controls.

| Key | Action |
| --- | --- |
| `p` | Play the selected item from the beginning |
| `r` | Resume from the saved Plex position when available |
| `o` | Play an optimized/transcoded stream for slow-starting media |
| `c` | Pause or resume the active `mpv` playback |
| `z` | Seek active playback back 10 seconds |
| `.` | Seek active playback forward 30 seconds |
| `x` | Stop the launched `mpv` process |
| `w` | Toggle watched / unwatched for the selected playable Plex item |

Playback controls are sent to the launched `mpv` process through IPC while
plex-tui has focus.

Playback behavior:

- Plex progress is updated in the background while playback is active.
- Press `o` on a slow-starting item to request an optimized Plex transcode for
  that launch without changing the default direct-play behavior.
- Saved audio/subtitle language preferences are applied when matching streams
  are available.
- Choosing an audio or subtitle track while playback is active also asks `mpv`
  to switch the active track when the launched stream exposes a matching track.
- Experimental terminal playback can be enabled from Settings. It is a novelty
  mode that suspends the TUI while mpv owns the terminal; external mpv remains
  the recommended watch path. Auto output prefers Kitty/Ghostty graphics and
  falls back to TCT, while Kitty, Sixel, TCT, and DRM can be forced for
  terminals and mpv builds that support them.
- Terminal playback forces Plex transcoding and uses 480p 2 Mbps when the
  configured transcode quality is Original. If you choose another transcode
  quality in Settings, terminal playback uses that instead.

Playback mode defaults to Plex direct/default behavior. Settings can force Plex
transcoding with Original, 1080p 8 Mbps, 720p 4 Mbps, or 480p 2 Mbps quality
presets. The default `mpv` launch uses `--autofit=80%`; Settings can override it
with values such as `90%`, `1280x720`, or `80%x80%`.

When Plex groups multiple files as versions of the same movie or episode, use
`V` to open the Play Version picker. The picker shows resolution, bitrate,
container, and filename, then plays the selected file for that launch. Normal
`p` and `r` playback remain unchanged.

## Playlist Management

Playlist actions are available from selected playable media, the top-level
Playlists sidebar row, and from inside playlist views. Use `u` to build a bulk
selection, then use the same add/remove actions on the selected set.

| Key | Where | Action |
| --- | --- | --- |
| `enter` | Playlists sidebar row | Browse all Plex playlists |
| `enter` | Playlist row/card | Open that playlist |
| `u` | Media item | Toggle the item in the bulk selection |
| `P` | Playable media item or bulk selection | Open the Add to Playlist picker |
| `enter` | Add to Playlist picker | Add the selected media to an existing playlist |
| `enter` | `New playlist...` row | Create a playlist containing the selected media |
| `backspace` / `delete` | Open playlist view | Remove selected items from that playlist |
| `e` | Playlist row/card or open playlist | Rename the playlist |
| `D` | Playlist row/card or open playlist | Confirm, then delete the playlist |

## Key Bindings

| Key | Action |
| --- | --- |
| `q` | Quit |
| `ctrl+r` | Reload Plex connection |
| `/` | Search the current view or library |
| `g` | Search all libraries through Plex |
| `?` | Show help |
| `tab` / `shift+tab` | Switch focus between Libraries and Media |
| `l` | Focus libraries |
| `m` | Focus media |
| `d` | Focus details directly |
| `space` | Run the alternate action for a selected library |
| `v` | Toggle list/grid view |
| `J` | Open Jump to Letter in a title-sorted movie or TV library |
| `pageup` / `pagedown` | Move one page in list or grid view |
| `,` | Show settings |
| `escape` | Clear search, go back, or close current view |
| `enter` | Open selected item |
| `O` | Open selected server movie in Plex Web |
| `Y` | Copy and show its Plex Web link |
| `p` | Play selected item from the beginning |
| `r` | Resume selected item from the saved Plex position |
| `b` | Open the selected TV episode's season |
| `B` | Open the selected TV episode's show |
| `o` | Play selected item as an optimized/transcoded stream |
| `V` | Choose a specific Plex media version |
| `c` | Pause or resume active playback |
| `z` / `.` | Seek active playback back / forward |
| `x` | Stop launched `mpv` |
| `w` | Mark selected item watched / unwatched |
| `P` | Add selected playable item to a playlist |
| `u` | Toggle selected item for bulk playlist actions |
| `backspace` / `delete` | Remove selected item from Continue Watching or a playlist |
| `e` / `D` | Rename / delete selected or open playlist |
| `a` / `s` | Choose audio / subtitle preference |
| `A` / `S` | Clear audio preference / cycle subtitle mode |

In the standard title-sorted Movies or TV library view, press `J` and type a
letter to move straight to that part of the library; `Esc` closes the picker
without moving. This is not a filter. Continue forward as usual or use
`pageup` to load earlier titles. `[` and `]` still move by letter group; `[`
can find the start of a previous group outside the loaded page.
The picker is not offered in filtered views such as Unwatched, Recently Added,
or search results.

Episode Details show the `b` and `B` TV context shortcuts when Plex reports
season or show parent keys.

Movie Details show `O` and `Y` when the movie belongs to the connected Plex
server. The link opens the exact item in the browser using its own Plex session;
it does not include the terminal app's token. Use Plex Web's Fix Match or Edit
Details there, if your account has permission. Over SSH or when browser launch
fails, `O` shows the URL instead. `Y` also shows the URL so it can be selected
manually if your terminal blocks remote clipboard access.

## Artwork

plex-tui has two artwork paths: poster rendering for real media and glyph cards
for Plex objects that are not posters.

- Default mode renders portable colored block art, so it works in ordinary
  terminals without native image support.
- In local Kitty and Ghostty sessions, `artwork_renderer = "auto"` renders native terminal
  images through Kitty Unicode placeholders when the terminal identity matches
  Kitty-compatible environment variables.
- `artwork_renderer = "kitty"` explicitly tries the Kitty graphics protocol in
  other compatible terminals.
- In recognized SSH sessions, Auto and Kitty both use portable block art,
  including inside tmux and Herdr. The image cache lives on the remote host.
  Settings shows the SSH fallback and keeps your saved renderer choice.
- In local tmux and Herdr sessions, Auto keeps portable block art. Select **Kitty** in Settings
  only with a Kitty/Ghostty-compatible outer terminal. Settings shows both the
  saved choice and the effective renderer.
- In a local tmux session, explicit Kitty wraps image commands in tmux's
  passthrough envelope. Enable `set -g allow-passthrough on` in your tmux
  configuration and reload it before starting plex-tui. The current pane's
  effective option must be `on` or `all`; pane overrides still apply. If that
  setting is disabled or cannot be checked, plex-tui uses block art. Restart
  plex-tui after changing the option because the check is cached.
- Herdr receives standard Kitty commands without tmux wrapping. Use a current
  Herdr version with graphics enabled (`kitty_graphics = true` under
  `[terminal]` in Herdr's configuration) and a compatible attached outer
  terminal. Auto remains block art because the pane identity alone does not
  establish the attached client's graphics support. Use Block if the client
  does not render native images.
- iTerm2 and WezTerm use block artwork. Their inline image protocols are not
  supported in plex-tui because they do not compose reliably inside Textual's
  retained full-screen layout. Full graphical artwork requires Kitty or Ghostty.
- Run interactive TUI checks with raw `make run` or direct `plex-tui`; terminal
  wrappers can interfere with Textual layout.
- Collections, playlists, categories, hubs, and query shelves use geometric
  glyph artwork instead of pretending to be missing posters.
- Compact, comfortable, and large density modes adjust card and poster sizing.

See [`collection-artwork-design.md`](collection-artwork-design.md) for the
design notes behind container artwork.

## Diagnostics

Playback diagnostics are written to `debug.log` in the app config directory.
Tokens are redacted from logged `mpv` arguments.

Useful paths:

```bash
plex-tui --config-path
plex-tui --debug-log-path
```

Collect environment information for issue reports:

```bash
plex-tui --diagnostics
```

Enable browsing performance timings before launch:

```bash
PLEX_TUI_PERF_LOG=1 plex-tui
```

Verbose grid artwork internals are quieter by default. Include them only when
debugging poster loading:

```bash
PLEX_TUI_PERF_LOG=1 PLEX_TUI_ARTWORK_LOG=1 plex-tui
```

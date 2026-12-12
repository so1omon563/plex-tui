from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from threading import Event
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from plextui.app import BrowseState, PlexTuiApp
from plextui.config import AppConfig
from plextui.models import LibraryItem, MediaItem
from plextui.player import PlayerError
from plextui.plex_service import MediaPage


def media(key, kind="movie"):
    return MediaItem(key, "", kind, key, kind == "movie", SimpleNamespace(TYPE=kind))


@pytest.fixture
def app(monkeypatch, tmp_path):
    monkeypatch.setattr("plextui.config.debug_log_path", lambda: tmp_path / "debug.log")
    app = PlexTuiApp()
    app.config = AppConfig("http://plex", "token", "client-id")
    app.browsing_stack = []
    app.bulk_selected_keys = set()
    app.detail_cache = {}
    app.detail_cache_invalidated_at = {}
    app.detail_refresh_token = 0
    app.help_visible = app.settings_visible = app.picker_visible = app.playlist_picker_visible = False
    app.input_mode = ""
    app.playlist_picker_item = None
    app.search_token = 0
    app.search_return_state = None
    app.navigation_token = 0
    app.navigation_worker = None
    app.loading_more = False
    app.call_from_thread = lambda callback, *args: callback(*args)
    for name in ("show_browse_state", "focus_media_browser", "set_status", "set_timer",
                 "show_error", "show_detail_text", "show_load_more_feedback", "post_message"):
        monkeypatch.setattr(app, name, Mock())
    app.selected_media = lambda: app.current_browse_state().items[0] if app.current_browse_state().items else None
    return app


def delayed_result(app, method, service_method, result, navigate, *args, error=False):
    started, release = Event(), Event()

    def request(*_args, **_kwargs):
        started.set()
        assert release.wait(5)
        if error:
            raise RuntimeError("delayed failure")
        return result

    app.service = SimpleNamespace(**{service_method: request})
    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(method.__wrapped__, app, *args)
        try:
            assert started.wait(3)
            navigate()
        finally:
            release.set()
        future.result(timeout=5)


@pytest.mark.parametrize("overlay", ["settings_visible", "help_visible", "picker_visible", "playlist_picker_visible"])
@pytest.mark.parametrize("error", [False, True])
def test_playback_refresh_preserves_open_overlay(app, overlay, error):
    old, fresh = media("old"), media("fresh")
    library = LibraryItem("Movies", "movies", "movie", object())
    state = BrowseState("Movies", [old], library, source="library:library", next_start=1, total=1)
    app.browsing_stack = [state]
    delayed_result(app, PlexTuiApp.refresh_current_browse_state, "library_entry_page",
                   MediaPage([fresh], start=0, total=1), lambda: setattr(app, overlay, True), error=error)
    assert app.current_browse_state() is state
    assert state.items == ([old] if error else [fresh])
    app.show_browse_state.assert_not_called()
    app.focus_media_browser.assert_not_called()
    app.show_error.assert_not_called()


def test_playback_refresh_still_repaints_current_browse_view(app):
    fresh = media("fresh")
    state = BrowseState("Continue Watching", [media("old")], source="continue_watching", next_start=1, total=1)
    app.browsing_stack = [state]
    delayed_result(app, PlexTuiApp.refresh_current_browse_state, "continue_watching_page",
                   MediaPage([fresh], start=0, total=1), lambda: None)
    assert state.items == [fresh]
    app.show_browse_state.assert_called_once_with(state, selected_key=None)
    app.focus_media_browser.assert_called_once()


@pytest.mark.parametrize("mutation", ["load_more", "remove"])
@pytest.mark.parametrize("error", [False, True])
def test_playback_refresh_preserves_concurrent_browse_changes(app, mutation, error):
    first, second = media("first"), media("second")
    state = BrowseState("Continue Watching", [first], source="continue_watching", next_start=1, total=2)
    app.browsing_stack = [state]
    app.config = replace(app.config, page_size=1)

    def mutate():
        if mutation == "load_more":
            app.service = SimpleNamespace(continue_watching_page=lambda start, size: MediaPage(
                [second], start=start, total=2,
            ))
            PlexTuiApp.load_more_media.__wrapped__(app)
        else:
            app.apply_continue_watching_removal(first)
        app.show_browse_state.reset_mock()
        app.focus_media_browser.reset_mock()

    delayed_result(app, PlexTuiApp.refresh_current_browse_state, "continue_watching_page",
                   MediaPage([first], start=0, total=2), mutate, error=error)
    assert state.items == ([first, second] if mutation == "load_more" else [])
    assert state.next_start == (2 if mutation == "load_more" else 0)
    assert state.total == (2 if mutation == "load_more" else 1)
    app.show_browse_state.assert_not_called()
    app.focus_media_browser.assert_not_called()
    app.show_error.assert_not_called()


def test_playback_refresh_does_not_restore_removed_playlist_items(app):
    playlist, first, second = media("playlist", "playlist"), media("first"), media("second")
    state = BrowseState("Playlist", [first, second], source="playlist", context_media=playlist,
                        next_start=2, total=2)
    app.browsing_stack = [state]
    delayed_result(app, PlexTuiApp.refresh_current_browse_state, "children", [first, second],
                   lambda: app.apply_playlist_removal(playlist, [first]))
    assert state.items == [second]
    assert state.next_start == state.total == 1


@pytest.mark.parametrize("mutation", ["refresh", "remove"])
@pytest.mark.parametrize("error", [False, True])
def test_paging_rejects_results_after_concurrent_browse_changes(app, mutation, error):
    first, second, fresh = media("first"), media("second"), media("fresh")
    state = BrowseState("Continue Watching", [first], source="continue_watching", next_start=1, total=2)
    app.browsing_stack = [state]
    app.config = replace(app.config, page_size=1)

    def mutate():
        if mutation == "refresh":
            app.service = SimpleNamespace(continue_watching_page=lambda start, size: MediaPage(
                [fresh], start=0, total=1,
            ))
            PlexTuiApp.refresh_current_browse_state.__wrapped__(app)
        else:
            app.apply_continue_watching_removal(first)
        app.show_browse_state.reset_mock()
        app.focus_media_browser.reset_mock()

    delayed_result(app, PlexTuiApp.load_more_media, "continue_watching_page",
                   MediaPage([second], start=1, total=2), mutate, error=error)
    assert state.items == ([fresh] if mutation == "refresh" else [])
    assert state.next_start == (1 if mutation == "refresh" else 0)
    assert state.total == 1
    assert not app.loading_more
    app.show_browse_state.assert_not_called()
    app.focus_media_browser.assert_not_called()
    app.show_error.assert_not_called()


@pytest.mark.parametrize("destination", ["other_playlist", "settings", "new_rename"])
def test_delayed_playlist_rename_preserves_current_context(app, destination):
    a, b = media("Playlist A", "playlist"), media("Playlist B", "playlist")
    shared = media("shared")
    parent = BrowseState("Playlists", [a, b], source="playlists", total=2)
    original = BrowseState(a.title, [shared], source="playlist", context_media=a, total=1)
    newer = BrowseState(b.title, [shared, media("b-only")], source="playlist", context_media=b, total=2)
    app.browsing_stack = [parent, original]
    app.playlist_picker_item = a
    renamed = replace(a, title="Renamed A")

    def navigate():
        if destination == "other_playlist":
            app.browsing_stack.append(newer)
        else:
            app.settings_visible = destination == "settings"
            if destination == "new_rename":
                app.playlist_picker_item = b
                app.input_mode = "playlist_rename"

    delayed_result(app, PlexTuiApp.rename_playlist, "rename_playlist", renamed, navigate, a, renamed.title)
    assert parent.items == [renamed, b]
    assert original.context_media is renamed
    assert original.title == renamed.title
    if destination == "other_playlist":
        assert app.playlist_action_target() is b
        assert newer.title == b.title
        assert newer.items == [shared, media("b-only")]
    elif destination == "new_rename":
        assert app.playlist_picker_item is b
    app.show_browse_state.assert_not_called()
    app.focus_media_browser.assert_not_called()


def test_current_playlist_rename_preserves_selected_media(app):
    playlist = media("Playlist", "playlist")
    selected = media("selected")
    state = BrowseState(playlist.title, [selected], source="playlist", context_media=playlist, total=1)
    app.browsing_stack = [state]
    renamed = replace(playlist, title="Renamed")
    app.apply_playlist_rename(playlist, renamed)
    assert app.playlist_action_target() is renamed
    assert state.title == renamed.title
    app.show_browse_state.assert_called_once_with(
        state, selected_key=selected.key, status_after_refresh="Renamed playlist to Renamed",
    )


def test_playlist_rename_discards_inflight_detail_reload(app):
    started, release = Event(), Event()

    def reload():
        started.set()
        assert release.wait(5)
        return SimpleNamespace(TYPE="playlist")

    playlist = replace(media("Favorites", "playlist"), raw=SimpleNamespace(TYPE="playlist", reload=reload))
    renamed = replace(playlist, title="Road Trip", raw=SimpleNamespace(TYPE="playlist"))
    other = media("other")
    app.browsing_stack = [BrowseState("Playlists", [playlist], source="playlists", total=1)]
    app.detail_cache[other.key] = other
    app.apply_media_details = Mock()

    with ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(PlexTuiApp.refresh_media_details.__wrapped__, app, playlist, 0)
        try:
            assert started.wait(3)
            app.settings_visible = True
            app.apply_playlist_rename(playlist, renamed)
        finally:
            release.set()
        future.result(timeout=5)

    assert app.current_browse_state().items == [renamed]
    assert app.detail_cache == {other.key: other}
    app.apply_media_details.assert_not_called()
    app.show_browse_state.assert_not_called()


@pytest.mark.parametrize("destination", ["other_playlist", "settings"])
def test_delayed_playlist_removal_updates_only_its_playlist(app, destination):
    a, b = media("Playlist A", "playlist"), media("Playlist B", "playlist")
    shared, remaining = media("shared"), media("remaining")
    original = BrowseState(a.title, [shared, remaining], source="playlist", context_media=a, total=2)
    newer = BrowseState(b.title, [shared, remaining], source="playlist", context_media=b, total=2)
    app.browsing_stack = [original]

    def navigate():
        if destination == "other_playlist":
            app.browsing_stack.append(newer)
        else:
            app.settings_visible = True

    delayed_result(app, PlexTuiApp.remove_playlist_items, "remove_items_from_playlist",
                   None, navigate, a, [shared])
    assert original.items == [remaining]
    assert original.total == 1
    assert newer.items == [shared, remaining]
    assert newer.total == 2
    app.show_browse_state.assert_not_called()
    app.focus_media_browser.assert_not_called()


def test_playlist_removal_does_not_decrement_twice(app):
    playlist = media("Playlist", "playlist")
    removed, remaining = media("removed"), media("remaining")
    state = BrowseState(playlist.title, [removed, remaining], source="playlist", context_media=playlist, total=2)
    app.browsing_stack = [state]
    app.apply_playlist_removal(playlist, [removed])
    app.apply_playlist_removal(playlist, [removed])
    assert state.items == [remaining]
    assert state.total == 1


@pytest.mark.parametrize("destination", ["library", "new_continue_watching", "settings", "back", "load_more", "unchanged"])
@pytest.mark.parametrize("error", [False, True])
def test_watched_refresh_respects_navigation_identity(app, destination, error):
    watched, fresh = media("watched"), media("fresh")
    original = BrowseState("Continue Watching", [watched], source="continue_watching", next_start=1, total=1)
    app.browsing_stack = [original]
    newer = BrowseState("New view", [media("other")], source=(
        "continue_watching" if destination == "new_continue_watching" else "library:library"
    ))

    def navigate():
        if destination == "unchanged":
            return
        if destination == "load_more":
            original.items.append(media("next"))
            original.next_start = original.total = 2
            original.page_revision += 1
            return
        app.invalidate_navigation_results()
        if destination in {"library", "new_continue_watching"}:
            app.browsing_stack = [newer]
        elif destination == "settings":
            app.settings_visible = True
        # Back can return to the identical state object; its older result is stale.

    delayed_result(app, PlexTuiApp.refresh_continue_watching_after_watched, "continue_watching_page",
                   MediaPage([fresh], start=0, total=1), navigate, watched, original, app.navigation_token, error=error)
    if destination == "unchanged":
        if error:
            app.show_error.assert_called_once()
        else:
            assert app.current_browse_state().items == [fresh]
            app.show_browse_state.assert_called_once()
    else:
        assert app.current_browse_state() is (newer if destination in {"library", "new_continue_watching"} else original)
        if destination == "load_more":
            assert [item.key for item in original.items] == ["watched", "next"]
        app.show_browse_state.assert_not_called()
        app.focus_media_browser.assert_not_called()
        app.show_error.assert_not_called()


def test_delayed_watched_mutation_does_not_refresh_a_new_view(app, monkeypatch):
    watched = media("watched")
    watched.raw.markWatched = lambda: app.service.mark_watched()
    original = BrowseState("Continue Watching", [watched], source="continue_watching")
    newer = BrowseState("Continue Watching", [media("other")], source="continue_watching")
    app.browsing_stack = [original]
    refresh = Mock()
    monkeypatch.setattr(app, "refresh_continue_watching_after_watched", refresh)

    def navigate():
        app.invalidate_navigation_results()
        app.browsing_stack = [newer]

    delayed_result(app, PlexTuiApp.toggle_watched_state, "mark_watched", watched.raw,
                   navigate, watched, original, app.navigation_token)
    assert app.current_browse_state() is newer
    refresh.assert_not_called()
    app.show_browse_state.assert_not_called()


@pytest.mark.parametrize("loaded", [1, 3])
@pytest.mark.parametrize("known_total", [True, False])
def test_continue_watching_removal_keeps_pagination_contiguous(app, loaded, known_total):
    all_items = [media(str(index)) for index in range(6)]
    state = BrowseState("Continue Watching", all_items[:loaded], source="continue_watching",
                        next_start=loaded, total=6 if known_total else None)
    app.browsing_stack = [state]
    app.config = replace(app.config, page_size=3)
    app.service = SimpleNamespace(continue_watching_page=lambda start, size: MediaPage(
        all_items[start:start + size], start=start, total=len(all_items),
    ))
    removed = all_items.pop(0)
    app.apply_continue_watching_removal(removed)
    assert state.next_start == loaded - 1
    assert state.total == (5 if known_total else None)
    app.apply_continue_watching_removal(removed)
    assert state.next_start == loaded - 1
    assert state.total == (5 if known_total else None)
    if known_total:
        PlexTuiApp.load_more_media.__wrapped__(app)
        assert state.items == all_items[:loaded - 1 + 3]
    else:
        assert state.items == all_items[:loaded - 1]


def test_repeated_continue_watching_removals_adjust_offset(app):
    items = [media(str(index)) for index in range(3)]
    state = BrowseState("Continue Watching", list(items), source="continue_watching", next_start=3, total=6)
    app.browsing_stack = [state]
    app.apply_continue_watching_removal(items[0])
    app.apply_continue_watching_removal(items[1])
    assert state.items == [items[2]]
    assert state.next_start == 1
    assert state.total == 4


@pytest.mark.parametrize("playing_selected", [False, True])
def test_live_stream_picker_scopes_choices_to_active_version(app, monkeypatch, playing_selected):
    selected = media("selected")
    app.browsing_stack = [BrowseState("Movies", [selected])]
    app.player = SimpleNamespace(active=True, version_part_id="part-2")
    app.active_playback_media = selected if playing_selected else media("other")
    app.call_navigation_from_thread = Mock()
    choices = Mock(return_value=[])
    monkeypatch.setattr("plextui.app.audio_choices", choices)
    PlexTuiApp.open_stream_picker.__wrapped__(app, selected, "audio")
    if playing_selected:
        choices.assert_called_once_with(selected.raw, version_part_id="part-2")
    else:
        choices.assert_called_once_with(selected.raw)


def test_missing_version_does_not_leave_previous_player_untracked(app, monkeypatch):
    selected = media("selected")
    previous = SimpleNamespace(active=True)
    app.player = previous
    app.active_playback_media = media("previous")
    stop = Mock()
    monkeypatch.setattr("plextui.app.stop_mpv", stop)
    monkeypatch.setattr("plextui.app.preferred_audio_choice", Mock(side_effect=PlayerError("version unavailable")))
    monkeypatch.setattr(app, "clear_playback_footer", Mock())
    monkeypatch.setattr(app, "show_playback_error", Mock())
    app.play_media(selected, resume=False, confirm_start_over=False, version_part_id="missing")
    stop.assert_called_once_with(previous)
    assert app.player is None
    assert app.active_playback_media is None
    app.show_playback_error.assert_called_once_with("version unavailable")


def test_late_playlist_delete_updates_retained_list_without_repainting(app):
    deleted, retained = media("deleted", "playlist"), media("retained", "playlist")
    playlists = BrowseState("Playlists", [deleted, retained], source="playlists", next_start=2, total=3)
    current = BrowseState("Retained", [media("movie")], source="playlist",
                          context_media=retained, next_start=1, total=1)
    app.browsing_stack = [playlists, current]

    app.apply_playlist_delete(deleted, playlists, 0)
    app.apply_playlist_delete(deleted, playlists, 0)

    assert (playlists.items, playlists.next_start, playlists.total, playlists.page_revision) == ([retained], 1, 2, 1)
    assert (current.next_start, current.total, current.page_revision) == (1, 1, 0)
    assert app.browsing_stack == [playlists, current]
    app.show_browse_state.assert_not_called()
    app.set_status.assert_not_called()


def test_delete_open_playlist_removes_retained_child_even_under_overlay(app):
    deleted = media("deleted", "playlist")
    playlists = BrowseState("Playlists", [deleted], source="playlists", total=1)
    current = BrowseState("Deleted", [media("movie")], source="playlist", context_media=deleted)
    search = BrowseState("Search", [media("movie")], source="fuzzy_search", context_media=deleted)
    app.browsing_stack = [playlists, current, search]
    app.search_return_state = current
    app.settings_visible = True

    app.apply_playlist_delete(deleted, current, 0)

    assert app.browsing_stack == [playlists]
    assert playlists.items == []
    assert app.search_return_state is None
    app.show_browse_state.assert_not_called()
    app.focus_media_browser.assert_not_called()


def test_delete_keeps_newer_episode_context_open(app):
    deleted = media("deleted", "playlist")
    episode = media("episode", "episode")
    playlists = BrowseState("Playlists", [deleted], source="playlists", total=1)
    playlist = BrowseState("Deleted", [episode], source="playlist", context_media=deleted)
    season = BrowseState("Season", [episode], source="library", context_media=media("season", "season"))
    app.browsing_stack = [playlists, playlist, season]
    app.navigation_token = 1

    app.apply_playlist_delete(deleted, playlist, 0)

    assert app.browsing_stack == [playlists, season]
    assert playlists.items == []
    assert app.current_browse_state() is season
    app.show_browse_state.assert_not_called()
    app.focus_media_browser.assert_not_called()
    app.set_status.assert_not_called()

import asyncio
from threading import Event
from dataclasses import replace

import pytest
from textual.widgets import ListView, Static

from plextui.app import BrowseState, LoadMoreRow, PlaylistTargetRow, PlexTuiApp, SettingsActionRow
from plextui.models import MediaItem


def media(key, kind="movie"):
    return MediaItem(key, "", kind, key, kind == "movie", object())

@pytest.fixture(autouse=True)
def disable_startup_plex_connection(monkeypatch):
    monkeypatch.setattr(PlexTuiApp, "load_server", lambda self: None)


async def wait_for_view(pilot, ready):
    for _ in range(40):
        await pilot.pause(0.05)
        if ready():
            return
    pytest.fail("The expected Textual view did not become ready")


def test_delete_preserves_an_unrelated_paged_view():
    async def check():
        deleted, remaining, next_item = media("playlist-a", "playlist"), media("movie-b"), media("movie-c")
        started, release = Event(), Event()
        class Service:
            def delete_playlist(self, playlist):
                assert playlist is deleted
                started.set()
                assert release.wait(5)
        app = PlexTuiApp()
        async with app.run_test() as pilot:
            app.service = Service()
            app.config = replace(app.config, auto_load_threshold=1)
            parent = BrowseState("Playlists", [deleted], source="playlists", total=1)
            app.browsing_stack = [parent]
            app.show_browse_state(parent)
            await wait_for_view(pilot, lambda: app.selected_media() is deleted)
            app.action_delete_playlist()
            worker = app.action_delete_playlist()
            assert worker is not None
            try:
                assert await asyncio.to_thread(started.wait, 3)
                view = BrowseState("Continue Watching", [remaining, next_item], source="continue_watching", next_start=2, total=3)
                app.browsing_stack = [view]
                app.show_browse_state(view)
                await wait_for_view(pilot, lambda: bool(app.query(LoadMoreRow)))
                assert (view.source, view.has_more) == ("continue_watching", True)
            finally:
                release.set()
            await asyncio.wait_for(worker.wait(), 5)
            await pilot.pause()
            assert (view.items, view.next_start, view.total, view.has_more) == ([remaining, next_item], 2, 3, True)
            assert app.query(LoadMoreRow)
    asyncio.run(check())


@pytest.mark.parametrize("create", [False, True], ids=["append", "create"])
@pytest.mark.parametrize("error", [False, True], ids=["success", "error"])
def test_append_or_create_does_not_replace_settings(create, error):
    async def check():
        selected, playlist = media("movie-a"), media("playlist", "playlist")
        started, release = Event(), Event()
        class Service:
            def request(self, *args):
                started.set()
                assert release.wait(5)
                if error:
                    raise RuntimeError("Plex failed")
                return playlist

            add_items_to_playlist = create_playlist_from_items = request
            def playlists(self):
                return [playlist]
        app = PlexTuiApp()
        async with app.run_test() as pilot:
            app.service = Service()
            view = BrowseState("Movies", [selected], source="library:library", total=1)
            app.browsing_stack = [view]
            app.show_browse_state(view)
            await wait_for_view(pilot, lambda: app.selected_media() is selected)
            picker_worker = app.action_add_to_playlist()
            assert picker_worker is not None
            await asyncio.wait_for(picker_worker.wait(), 5)
            await wait_for_view(pilot, lambda: bool(app.query(PlaylistTargetRow)))
            assert app.playlist_picker_visible
            worker = app.save_playlist_name_input("playlist") if create else app.choose_playlist_target(playlist)
            assert worker is not None
            try:
                assert await asyncio.to_thread(started.wait, 3)
                await pilot.press("comma")
                await wait_for_view(pilot, lambda: bool(app.query(SettingsActionRow)))
                assert app.settings_visible
                settings_rows = list(app.query_one("#media", ListView).children)
                assert settings_rows
                status = app.query_one("#status", Static).render()
                focus = app.focused
            finally:
                release.set()
            await asyncio.wait_for(worker.wait(), 5)
            await pilot.pause()
            assert list(app.query_one("#media", ListView).children) == settings_rows
            assert app.query_one("#status", Static).render() == status
            assert app.focused is focus
    asyncio.run(check())

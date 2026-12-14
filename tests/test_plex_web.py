from __future__ import annotations

import asyncio
import threading
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock
from urllib.parse import parse_qs, urlsplit

import pytest
from plexapi.server import PlexServer

import plextui.app as app_module
from plextui.app import BrowseState, PlexTuiApp, PlexWebLinkScreen
from plextui.config import AppConfig
from plextui.models import MediaItem
from plextui.plex_service import MediaPage, plex_web_movie_url


def movie(rating_key: int | str = 42, server_id: str = "server-A") -> MediaItem:
    server = SimpleNamespace(machineIdentifier=server_id)
    raw = SimpleNamespace(TYPE="movie", ratingKey=rating_key, _server=server, key="/ignored?X-Plex-Token=fake-token")
    return MediaItem("Same misleading title", "", "movie", str(rating_key), True, raw)


def test_movie_web_url_matches_plexapi_route_without_using_untrusted_raw_url():
    item = movie()
    url = plex_web_movie_url(item, "server-A")
    assert url == PlexServer._buildWebURL(item.raw._server, endpoint="details", key="/library/metadata/42")
    fragment = urlsplit(url).fragment
    assert parse_qs(fragment.partition("?")[2]) == {"key": ["/library/metadata/42"]}
    assert "fake-token" not in url


@pytest.mark.parametrize("item, server_id", [
    (movie(server_id="wrong-server"), "server-A"),
    (movie("https://other.example/42"), "server-A"),
    (movie(), ""),
    (movie(server_id="bad/server"), "bad/server"),
    (replace(movie(), kind="episode"), "server-A"),
    (replace(movie(), raw=SimpleNamespace(ratingKey=42)), "server-A"),
])
def test_movie_web_url_refuses_unsupported_or_ambiguous_item(item, server_id):
    assert plex_web_movie_url(item, server_id) is None


@pytest.mark.parametrize("mode", ["local", "ssh", "browser-failed", "browser-error", "discover", "vod"])
def test_movie_plex_web_keys(monkeypatch, mode):
    first, second = movie(42), movie(97)
    url = plex_web_movie_url(second, "server-A")
    browser = Mock(return_value=mode != "browser-failed")
    if mode == "browser-error":
        browser.side_effect = app_module.webbrowser.Error("no browser")
    monkeypatch.setattr(app_module.webbrowser, "open", browser)
    monkeypatch.setattr(app_module, "ssh_session_detected", lambda: mode == "ssh")
    monkeypatch.setattr(PlexTuiApp, "load_server", lambda self: None)
    monkeypatch.setattr(PlexTuiApp, "schedule_media_detail_refresh", lambda *_: None)

    async def run():
        app = PlexTuiApp()
        copy = Mock()
        monkeypatch.setattr(app, "copy_to_clipboard", copy)
        async with app.run_test(size=(120, 35)) as pilot:
            app.config = AppConfig("http://plex.test", "not-in-link", "client")
            app.service = SimpleNamespace(server_identifier="server-A")
            source = mode if mode in {"discover", "vod"} else "library:1"
            state = BrowseState("Movies", [first, second], source=source)
            app.browsing_stack = [state]
            app.show_browse_state(state, selected_key=second.key)
            app.focus_media_browser()
            await pilot.pause()
            assert app.selected_media() == second
            await pilot.press("d")
            await pilot.pause()

            if mode in {"discover", "vod"}:
                assert not any("copies link" in action for action in app.media_detail_actions(second))
                await pilot.press("O", "Y")
                browser.assert_not_called()
                copy.assert_not_called()
                assert not isinstance(app.screen, PlexWebLinkScreen)
                return

            assert "Plex Web: O opens / Y copies link" in app.media_detail_actions(second)
            await pilot.press("O")
            await pilot.pause()
            if mode == "ssh":
                browser.assert_not_called()
            else:
                browser.assert_called_once_with(url)

            if mode != "local":
                assert isinstance(app.screen, PlexWebLinkScreen)
                assert app.screen.url == url
                await pilot.press("c")
                copy.assert_called_once_with(url)
                await pilot.press("escape")
                await pilot.pause()
                assert app.selected_media() == second
                copy.reset_mock()
            else:
                assert not isinstance(app.screen, PlexWebLinkScreen)

            await pilot.press("Y")
            await pilot.pause()
            copy.assert_called_once_with(url)
            assert isinstance(app.screen, PlexWebLinkScreen)
            assert app.screen.url == url
            await pilot.press("escape")
            await pilot.pause()
            assert app.selected_media() == second
            assert app.browsing_stack == [state]

    asyncio.run(run())


def test_slow_browser_launch_does_not_block_navigation_or_show_stale_fallback(monkeypatch):
    started, release = threading.Event(), threading.Event()
    first, second = movie(42), movie(97)

    def open_browser(url):
        assert url == plex_web_movie_url(second, "server-A")
        started.set()
        release.wait(4)
        return False

    monkeypatch.setattr(app_module.webbrowser, "open", open_browser)
    monkeypatch.setattr(app_module, "ssh_session_detected", lambda: False)
    monkeypatch.setattr(PlexTuiApp, "load_server", lambda self: None)
    monkeypatch.setattr(PlexTuiApp, "schedule_media_detail_refresh", lambda *_: None)

    async def run():
        app = PlexTuiApp()
        async with app.run_test(size=(120, 35)) as pilot:
            app.config = AppConfig("http://plex.test", "not-in-link", "client", media_view="list")
            app.service = SimpleNamespace(server_identifier="server-A")
            state = BrowseState("Movies", [first, second], source="library:1")
            app.browsing_stack = [state]
            app.show_browse_state(state, selected_key=second.key)
            app.focus_media_browser()
            await pilot.pause()
            try:
                await pilot.press("O")
                assert await asyncio.to_thread(started.wait, 2)
                assert not isinstance(app.screen, PlexWebLinkScreen)
                await pilot.press("up")
                assert app.selected_media() == first
            finally:
                release.set()
            await asyncio.wait_for(app.workers.wait_for_complete(), 5)
            await pilot.pause()
            assert not isinstance(app.screen, PlexWebLinkScreen)
            assert app.selected_media() == first

    asyncio.run(run())


def test_playback_refresh_waits_to_repaint_until_link_dialog_closes(monkeypatch):
    started, release = threading.Event(), threading.Event()
    original = movie()
    fresh = replace(original, title="Refreshed movie")
    monkeypatch.setattr(PlexTuiApp, "load_server", lambda self: None)
    monkeypatch.setattr(PlexTuiApp, "schedule_media_detail_refresh", lambda *_: None)

    class Service:
        server_identifier = "server-A"

        def continue_watching_page(self, start, size):
            started.set()
            assert release.wait(6)
            return MediaPage([fresh], start=0, total=1)

    async def run():
        app = PlexTuiApp()
        async with app.run_test(size=(120, 35)) as pilot:
            app.config = AppConfig("http://plex.test", "not-in-link", "client", media_view="list")
            app.service = Service()
            state = BrowseState("Continue Watching", [original], source="continue_watching")
            app.browsing_stack = [state]
            app.show_browse_state(state)
            app.focus_media_browser()
            await pilot.pause()
            worker = app.refresh_current_browse_state(selected_key=original.key)
            try:
                assert await asyncio.to_thread(started.wait, 2)
                await pilot.press("Y")
                await pilot.pause()
                dialog = app.screen
                assert isinstance(dialog, PlexWebLinkScreen)
                focus = app.focused
                old_rows = list(app.query_one("#media").children)
            finally:
                release.set()
            await asyncio.wait_for(worker.wait(), 5)
            await pilot.pause()
            assert state.items == [fresh]
            assert app.screen is dialog
            assert app.focused is focus
            assert list(app.query_one("#media").children) == old_rows
            await pilot.press("escape")
            await pilot.pause()
            assert app.selected_media() == fresh

    asyncio.run(run())

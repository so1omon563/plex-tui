from __future__ import annotations

import asyncio
import threading
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pytest
from plexapi.library import FirstCharacter
from textual.widgets import ListView

from plextui.app import BrowseState, JumpToLetterScreen, MediaGrid, PlexTuiApp, can_search_locally
from plextui.config import AppConfig
from plextui.models import LibraryItem, MediaItem
from plextui.plex_service import MediaPage, PlexService


def raw_movie(index, title, kind="movie", *, sort_title=None):
    return SimpleNamespace(TYPE=kind, title=title, titleSort=sort_title or title, ratingKey=index)


def movie(index, title, kind="movie"):
    return MediaItem(title, "", kind, str(index), kind == "movie", raw_movie(index, title, kind))


class PlexRows(list):
    def __init__(self, rows, total):
        super().__init__(rows)
        self.totalSize = total


@pytest.mark.parametrize("kind, type_id", [("movie", "1"), ("show", "2")])
def test_plex_letter_index_seeks_one_ordinary_title_page(kind, type_id):
    calls = []

    class Library:
        def fetchItems(self, key, cls):
            calls.append(("index", key, cls))
            return [SimpleNamespace(title=label, size=count) for label, count in [("#", 2), ("A", 320), ("S", 3)]]

        def all(self, **kwargs):
            calls.append(("page", kwargs))
            return PlexRows(
                [raw_movie(322, "Apple", kind), raw_movie(323, "The Summit", kind, sort_title="Summit")],
                325,
            )

    service = object.__new__(PlexService)
    library = LibraryItem("Library", "5", kind, Library())
    page, key = service.library_letter_page(library, "S", 20)
    assert key == "323"
    assert page.start == 321 and page.next_start == 323
    assert calls == [
        ("index", calls[0][1], FirstCharacter),
        ("page", {"maxresults": 20, "container_start": 321, "container_size": 20, "sort": "titleSort:asc"}),
    ]
    assert urlsplit(calls[0][1]).path == "/library/sections/5/firstCharacter"
    assert parse_qs(urlsplit(calls[0][1]).query) == {"type": [type_id], "sort": ["titleSort:asc"]}
    calls.clear()
    assert service.library_letter_page(library, "Z", 20) is None
    assert [call[0] for call in calls] == ["index"]


@pytest.mark.parametrize("total, before, target", [(10, "A", "S"), (4, "S", "S"), (4, "A", "T")])
def test_plex_letter_jump_rejects_stale_index(total, before, target):
    raw = SimpleNamespace(
        fetchItems=lambda *a, **k: [SimpleNamespace(title="A", size="2"), SimpleNamespace(title="S", size="2")],
        all=lambda **k: PlexRows([raw_movie(2, before), raw_movie(3, target)], total),
    )
    service = object.__new__(PlexService)
    with pytest.raises(ValueError, match="no longer matches"):
        service.library_letter_page(LibraryItem("Movies", "1", "movie", raw), "S", 2)


@pytest.mark.parametrize("view,kind", [("list", "movie"), ("grid", "show")])
def test_type_letter_and_continue_paging_in_same_library(monkeypatch, view, kind):
    scoped = LibraryItem("Library", "1", kind, None)
    data = [movie(i + 1, f"{'A' if i < 100 else 'S' if i < 140 else 'Z'} {i:03}", kind) for i in range(150)]
    calls = []

    class Service:
        def library_page(self, library, start, size):
            assert library is scoped
            calls.append((start, size))
            return MediaPage(data[start:start + size], start, len(data))

        def library_entry_page(self, library, entry, start, size):
            assert entry == "library"
            return self.library_page(library, start, size)

        def library_letter_page(self, library, letter, size):
            offsets = {"A": 0, "S": 100, "Z": 140}
            if letter not in offsets:
                return None
            i = offsets[letter]
            return self.library_page(library, max(0, i - 1), size), data[i].key

    async def choose(app, pilot, letter):
        await pilot.press("J")
        assert isinstance(app.screen, JumpToLetterScreen)
        await pilot.press(letter)
        for _ in range(35):
            await pilot.pause(0.03)
            if not app.workers and not isinstance(app.screen, JumpToLetterScreen):
                break

    monkeypatch.setattr(PlexTuiApp, "load_server", lambda *_: None)
    monkeypatch.setattr(PlexTuiApp, "schedule_media_detail_refresh", lambda *_: None)

    async def run():
        app = PlexTuiApp()
        async with app.run_test(size=(120, 35)) as pilot:
            app.config = AppConfig("http://plex.test", "token", "client", media_view=view, page_size=20, auto_load_threshold=0)
            app.service = Service()
            state = BrowseState("Library", data[:20], scoped, source="library:library", next_start=20, total=len(data))
            app.browsing_stack = [state]
            app.show_browse_state(state)
            app.focus_media_browser()
            await pilot.pause()
            await choose(app, pilot, "s")
            assert app.selected_media() == data[100]
            assert calls == [(99, 20)]
            assert app.current_browse_state() is state and state.window_start == 99
            assert isinstance(app.focused, (MediaGrid if view == "grid" else ListView))
            assert "Library: J jumps to a letter" in app.media_detail_actions(data[100])

            await choose(app, pilot, "x")
            assert app.selected_media() == data[100]
            assert "No titles starting with X" in str(app.query_one("#status").content)

            await pilot.press("J", "escape")
            assert app.selected_media() == data[100]
            assert calls == [(99, 20)]

            for _ in range(20):
                await pilot.press("pagedown")
                if len(calls) >= 2:
                    break
            await asyncio.wait_for(app.workers.wait_for_complete(), 5)
            await pilot.pause()
            assert calls[1] == (119, 20)
            assert state.window_start == 99

            await choose(app, pilot, "z")
            assert app.selected_media() == data[140] and state.next_start == len(data)
            assert not can_search_locally(state)
            worker = app.refresh_current_browse_state(selected_key=data[140].key)
            await asyncio.wait_for(worker.wait(), 5)
            await pilot.pause()
            assert calls[-1] == (139, 20)
            assert state.window_start == 139 and app.selected_media() == data[140]

            for _ in range(3):
                await pilot.press("pageup")
                if len(calls) >= 5:
                    break
            await asyncio.wait_for(app.workers.wait_for_complete(), 5)
            await pilot.pause()
            assert calls[-1] == (119, 20)
            assert state.window_start == 119 and state.next_start == len(data)
            assert app.selected_media() in data[119:139]
            await choose(app, pilot, "a")
            assert app.selected_media() == data[0] and state.window_start == 0
            assert calls[-1] == (0, 20)

    asyncio.run(run())


def test_slow_jump_cannot_replace_new_view(monkeypatch):
    started, release = threading.Event(), threading.Event()
    library = LibraryItem("Movies", "1", "movie", None)
    first, late = movie(1, "Apple"), movie(2, "Summit")

    class Service:
        def library_letter_page(self, *args):
            started.set()
            assert release.wait(5)
            return MediaPage([late], 1, 2), late.key

    monkeypatch.setattr(PlexTuiApp, "load_server", lambda *_: None)
    monkeypatch.setattr(PlexTuiApp, "schedule_media_detail_refresh", lambda *_: None)

    async def run():
        app = PlexTuiApp()
        async with app.run_test(size=(120, 35)) as pilot:
            app.service = Service()
            old = BrowseState("Movies", [first], library, source="library:library")
            app.browsing_stack = [old]
            app.show_browse_state(old)
            app.focus_media_browser()
            await pilot.pause()
            try:
                await pilot.press("J", "s")
                assert await asyncio.to_thread(started.wait, 2)
                await pilot.press("escape")
                await pilot.pause()
                assert app.current_browse_state() is None
                await pilot.press("J")
                assert not isinstance(app.screen, JumpToLetterScreen)
            finally:
                release.set()
            await asyncio.wait_for(app.workers.wait_for_complete(), 5)
            await pilot.pause()
            assert app.current_browse_state() is None and old.items == [first]

    asyncio.run(run())


def test_real_plexapi_parser_uses_index_then_offset_with_fixture_responses(monkeypatch):
    from xml.etree.ElementTree import fromstring

    from plexapi.library import MovieSection

    requests = []

    def query(path, headers=None, **kwargs):
        request = urlsplit(path)
        args = parse_qs(request.query)
        pagination = {} if headers is None else headers
        requests.append((request.path, args, pagination))
        if request.path.endswith("/firstCharacter"):
            return fromstring("""
              <MediaContainer size="3" totalSize="3" offset="0">
                <Directory title="#" size="10" key="%23"/>
                <Directory title="A" size="1200" key="A"/>
                <Directory title="S" size="3" key="S"/>
              </MediaContainer>""")
        return fromstring("""
          <MediaContainer size="4" totalSize="1213" offset="1209">
            <Video type="movie" title="An Arrival" titleSort="Arrival" ratingKey="9" key="/library/metadata/9"/>
            <Video type="movie" title="The Summit" titleSort="Summit" ratingKey="42" key="/library/metadata/42"/>
            <Video type="movie" title="Sunrise" ratingKey="43" key="/library/metadata/43"/>
            <Video type="movie" title="Sunset" ratingKey="44" key="/library/metadata/44"/>
          </MediaContainer>""")

    server = SimpleNamespace(query=query, _baseurl="http://plex.test")
    section = MovieSection(server, fromstring('<Directory type="movie" key="5" title="Movies"/>'))
    monkeypatch.setattr(section, "listSorts", lambda *_: [SimpleNamespace(key="titleSort")])
    service = object.__new__(PlexService)
    library = LibraryItem("Movies", "5", "movie", section)
    page, key = service.library_letter_page(library, "S", 4)
    assert page.start == 1209 and page.next_start == 1213 and key == "42"
    assert len(requests) == 2
    assert requests[0][:2] == ("/library/sections/5/firstCharacter", {"type": ["1"], "sort": ["titleSort:asc"]})
    path, params, headers = requests[1]
    assert path == "/library/sections/5/all"
    assert params["type"] == ["1"] and params["sort"] == ["movie.titleSort:asc"]
    assert headers["X-Plex-Container-Start"] == "1209"
    assert headers["X-Plex-Container-Size"] == "4"

from __future__ import annotations

import asyncio
import threading
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit

import pytest
from plexapi.library import FirstCharacter
from textual.widgets import ListItem, ListView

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

        def library_previous_letter_page(self, library, offset, initial, size):
            assert initial == data[offset].title[0]
            previous = 100 if offset >= 140 else 0 if offset >= 100 else None
            if previous is None:
                return None
            return self.library_page(library, max(0, previous - 1), size), data[previous].key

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
            await choose(app, pilot, "z")
            await pilot.press("left_square_bracket")
            await asyncio.wait_for(app.workers.wait_for_complete(), 5)
            await pilot.pause()
            assert app.selected_media() == data[100]
            assert calls[-1] == (99, 20)
            await pilot.press("left_square_bracket")
            await asyncio.wait_for(app.workers.wait_for_complete(), 5)
            await pilot.pause()
            assert app.selected_media() == data[0]
            assert calls[-1] == (0, 20)
            await choose(app, pilot, "a")
            assert app.selected_media() == data[0] and state.window_start == 0
            assert calls[-1] == (0, 20)

    asyncio.run(run())


@pytest.mark.parametrize("view,nav_key", [("list", "down"), ("grid", "right")])
@pytest.mark.parametrize(
    "move_selection,switch_pane",
    [(True, True), (True, False), (False, True), (False, False)],
    ids=["selection_and_focus", "selection", "focus", "none"],
)
def test_delayed_page_up_respects_newer_selection_and_focus(monkeypatch, view, nav_key, move_selection, switch_pane):
    started, release = threading.Event(), threading.Event()
    library = LibraryItem("Movies", "1", "movie", None)
    data = [movie(i, f"{'A' if i < 60 else 'B' if i < 120 else 'Z'}{i:04}") for i in range(145)]

    class Service:
        def library_letter_page(self, scoped, letter, size):
            assert (scoped, letter, size) == (library, "B", 20)
            return MediaPage(data[59:79], 59, len(data)), data[60].key

        def library_page(self, scoped, start, size):
            assert (scoped, start, size) == (library, 39, 20)
            started.set()
            assert release.wait(10)
            return MediaPage(data[start:start + size], start, len(data))

    monkeypatch.setattr(PlexTuiApp, "load_server", lambda *_: None)
    monkeypatch.setattr(PlexTuiApp, "schedule_media_detail_refresh", lambda *_: None)

    async def run():
        app = PlexTuiApp()
        async with app.run_test(size=(120, 35)) as pilot:
            app.config = AppConfig(
                "http://plex.test", "token", "client", media_view=view, page_size=20, auto_load_threshold=0,
            )
            app.service = Service()
            state = BrowseState("Movies", data[:20], library, source="library:library", next_start=20, total=len(data))
            app.browsing_stack = [state]
            app.show_browse_state(state)
            app.focus_media_browser()
            await pilot.pause()

            await pilot.press("J", "b")
            await asyncio.wait_for(app.workers.wait_for_complete(), 5)
            await pilot.pause()
            assert state.window_start == 59
            assert app.selected_media() == data[60]
            media_browser = app.focused
            assert getattr(media_browser, "id", None) == ("media-grid" if view == "grid" else "media")
            step = media_browser.page_size if isinstance(media_browser, MediaGrid) else 20
            page_target = data[max(39, 60 - step)]

            try:
                await pilot.press("pageup")
                assert await asyncio.to_thread(started.wait, 3)
                if move_selection:
                    await pilot.press(nav_key)
                if switch_pane:
                    await pilot.press("l")
                selection = data[61 if move_selection else 60]
                focused = app.query_one("#libraries") if switch_pane else media_browser
                assert (app.selected_media(), app.focused) == (selection, focused)
            finally:
                release.set()

            await asyncio.wait_for(app.workers.wait_for_complete(), 5)
            await pilot.pause()
            if move_selection or switch_pane:
                assert (app.selected_media(), app.focused) == (selection, focused)
            else:
                assert (app.selected_media(), app.focused) == (page_target, media_browser)
                assert state.items == data[39:79] and state.next_start == 79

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


@pytest.mark.parametrize("fails", [False, True])
def test_slow_jump_does_not_replace_refreshed_rows_or_status(monkeypatch, fails):
    started, release = threading.Event(), threading.Event()
    library = LibraryItem("Movies", "1", "movie", None)
    first, late, fresh = movie(1, "Apple"), movie(2, "Summit"), movie(3, "Apricot")

    class Service:
        def library_letter_page(self, *args):
            started.set()
            assert release.wait(5)
            if fails:
                raise ValueError("Stale index")
            return MediaPage([late], 1, 2), late.key

        def library_entry_page(self, library, entry, start, size):
            return MediaPage([first, fresh], 0, 3)

    monkeypatch.setattr(PlexTuiApp, "load_server", lambda *_: None)
    monkeypatch.setattr(PlexTuiApp, "schedule_media_detail_refresh", lambda *_: None)

    async def run():
        app = PlexTuiApp()
        async with app.run_test(size=(120, 35)) as pilot:
            app.config = AppConfig("http://plex.test", "token", "client", auto_load_threshold=0)
            app.service = Service()
            state = BrowseState("Movies", [first], library, source="library:library", next_start=1, total=2)
            app.browsing_stack = [state]
            app.show_browse_state(state)
            app.focus_media_browser()
            await pilot.pause()
            try:
                await pilot.press("J", "s")
                assert await asyncio.to_thread(started.wait, 2)
                await asyncio.wait_for(app.refresh_current_browse_state(selected_key=first.key).wait(), 3)
                await pilot.pause()
                assert state.items == [first, fresh] and app.selected_media() == first
                status = str(app.query_one("#status").content)
            finally:
                release.set()
            await asyncio.wait_for(app.workers.wait_for_complete(), 5)
            await pilot.pause()
            assert state.items == [first, fresh] and state.total == 3 and state.next_start == 2
            assert app.selected_media() == first
            assert str(app.query_one("#status").content) == status

    asyncio.run(run())


def test_live_tv_paging_finishes_guide_fetch_behind_help(monkeypatch):
    started, release = threading.Event(), threading.Event()
    first = MediaItem("First", "", "livetv", "first", True, SimpleNamespace(grid_key="first", guide_status="loading"))
    second = MediaItem("Second", "", "livetv", "second", True, SimpleNamespace(grid_key="second"))

    class Service:
        guide_keys = []

        def hosted_live_tv_page(self, *args, **kwargs):
            started.set()
            assert release.wait(5)
            return MediaPage([second], 1, 3)

        def enrich_hosted_live_tv_channels(self, items):
            self.guide_keys.extend(item.key for item in items)
            return []

    monkeypatch.setattr(PlexTuiApp, "load_server", lambda *_: None)
    monkeypatch.setattr(PlexTuiApp, "schedule_media_detail_refresh", lambda *_: None)

    async def run():
        app = PlexTuiApp()
        async with app.run_test(size=(120, 35)) as pilot:
            app.config = AppConfig("http://plex.test", "token", "client", auto_load_threshold=0)
            app.service = Service()
            state = BrowseState("Live TV", [first], source="livetv", next_start=1, total=3)
            app.browsing_stack = [state]
            app.show_browse_state(state)
            app.focus_media_browser()
            await pilot.pause()
            worker = app.load_more_media(selected_key=first.key)
            try:
                assert await asyncio.to_thread(started.wait, 2)
                await asyncio.sleep(0.1)
                app.action_show_help()
                help_rows = app.query_one("#media", ListView)
                for _ in range(50):
                    await asyncio.sleep(0.02)
                    help_row = help_rows.highlighted_child
                    if type(help_row) is ListItem:
                        break
                else:
                    pytest.fail("Help rows never appeared")
            finally:
                release.set()
            await asyncio.wait_for(worker.wait(), 5)
            await asyncio.wait_for(app.workers.wait_for_complete(), 5)
            await asyncio.sleep(0.1)
            assert app.service.guide_keys == ["second"]
            assert app.help_visible and app.query_one("#media", ListView).highlighted_child is help_row
            assert str(app.query_one("#status").content) == "Help"
            await pilot.press("escape")
            await pilot.pause()
            assert state.items[0].raw.guide_status == "loading"
            assert state.items[1].raw.guide_status == "unavailable"
            assert not app.help_visible

    asyncio.run(run())


def test_previous_letter_uses_index_for_truncated_group_and_numeric_bucket():
    data = [raw_movie(i, f"{'1' if i < 2 else 'R' if i < 1202 else 'S'} {i:04}") for i in range(1205)]
    calls = []

    def fetch_index(*args, **kwargs):
        calls.append("index")
        return [SimpleNamespace(title=label, size=count) for label, count in [("#", 2), ("R", 1200), ("S", 3)]]

    def fetch_page(container_start, container_size, **kwargs):
        calls.append((container_start, container_size))
        return PlexRows(data[container_start:container_start + container_size], len(data))

    library = LibraryItem("Movies", "1", "movie", SimpleNamespace(fetchItems=fetch_index, all=fetch_page))
    service = object.__new__(PlexService)
    page, key = service.library_previous_letter_page(library, 1204, "S", 4)
    assert page.start == 1 and key == "2"
    page, key = service.library_previous_letter_page(library, 2, "R", 4)
    assert page.start == 0 and key == "0"
    assert service.library_previous_letter_page(library, 1, "1", 4) is None
    assert calls == ["index", (1, 4), "index", (0, 4), "index"]
    with pytest.raises(ValueError, match="no longer matches"):
        service.library_previous_letter_page(library, 1201, "S", 4)

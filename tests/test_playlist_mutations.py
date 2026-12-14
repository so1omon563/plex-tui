from __future__ import annotations

import asyncio
from threading import Event
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit
from xml.etree.ElementTree import Element, SubElement, fromstring

import pytest
from plexapi.playlist import Playlist
from plexapi.server import PlexServer
from textual.events import Key
from textual.widgets import Input, ListView

from plextui.app import EmptyStateRow, MediaRow, PlexTuiApp
from plextui.config import AppConfig
from plextui.models import MediaItem
from plextui.plex_service import PlexService


class FakePlaylistServer(PlexServer):
    """Stateful Plex endpoints; all Playlist and Movie objects use PlexAPI's XML parser."""

    def __init__(self):
        self.titles = {"99": "Old", "100": "Other"}
        self.members = {"99": [1, 2, 3], "100": [2, 3]}
        self.calls = []
        self.loading_gate: Event | None = None
        super().__init__(
            "http://plex.invalid", "fake-token",
            session=SimpleNamespace(put=lambda: None, delete=lambda: None),
        )

    def query(self, key, method=None, **kwargs):
        url = urlsplit(key)
        path = url.path
        query = parse_qs(url.query)
        if path == "/":
            return fromstring('<MediaContainer friendlyName="Fake Plex" machineIdentifier="fake-plex"/>')
        if method is self._session.put:
            self.calls.append(("PUT", path))
            playlist_id = path.split("/")[2]
            if path.endswith("/items"):
                new_members = query["uri"][0].rsplit("/", 1)[1].split(",")
                self.members[playlist_id].extend(map(int, new_members))
            else:
                # Make the returned title distinguishable from the submitted input.
                self.titles[playlist_id] = " ".join(query["title"][0].split())
            return Element("MediaContainer")
        if method is self._session.delete:
            self.calls.append(("DELETE", path))
            _, _, playlist_id, _, entry_id = path.split("/")
            self.members[playlist_id].remove(int(entry_id) - 1000)
            return Element("MediaContainer")

        self.calls.append(("GET", path))
        gate = self.loading_gate
        if gate is not None and (path == "/playlists" or path.endswith("/items")):
            if not gate.wait(timeout=5):
                raise AssertionError("playlist loading row did not settle")
        data = Element("MediaContainer")
        if path == "/playlists":
            for playlist_id in self.titles:
                self._playlist_xml(data, playlist_id)
        elif path.startswith("/playlists/"):
            playlist_id = path.split("/")[2]
            if path.endswith("/items"):
                for member in self.members[playlist_id]:
                    self._movie_xml(data, member)
            else:
                self._playlist_xml(data, playlist_id)
        elif path.startswith("/library/metadata/"):
            self._movie_xml(data, int(path.rsplit("/", 1)[1]))
        else:
            raise AssertionError(f"unexpected Plex request: {key}")
        data.set("size", str(len(data)))
        return data

    def _playlist_xml(self, data, playlist_id):
        SubElement(data, "Playlist", type="playlist", key=f"/playlists/{playlist_id}/items",
                   ratingKey=playlist_id, title=self.titles[playlist_id], duration="10000",
                   leafCount=str(len(self.members[playlist_id])), playlistType="video", smart="0")

    @staticmethod
    def _movie_xml(data, member):
        SubElement(data, "Video", type="movie", key=f"/library/metadata/{member}",
                   ratingKey=str(member), title=f"Movie {member}", year="2020", duration="10000",
                   playlistItemID=str(1000 + member))


@pytest.fixture
def plex(monkeypatch):
    server = FakePlaylistServer()
    monkeypatch.setattr("plextui.plex_service.PlexServer", lambda *_: server)
    config = AppConfig("http://plex.invalid", "fake-token", "client", media_view="list", artwork_mode="off")
    return PlexService(config), server


def titles(items: list[MediaItem]) -> list[str]:
    return [item.title for item in items]


def test_rename_reads_authoritative_metadata_without_loading_membership(plex):
    service, server = plex
    server.members["99"].clear()
    playlist = service.playlists()[0]
    assert isinstance(playlist.raw, Playlist)
    server.calls.clear()

    renamed = service.rename_playlist(playlist, "A  New Title")

    assert renamed.key == playlist.key
    assert renamed.title == renamed.raw.title == server.titles["99"] == "A New Title"
    assert server.calls == [("PUT", "/playlists/99"), ("GET", "/playlists/99")]


def test_membership_mutations_invalidate_only_their_target(plex):
    service, server = plex
    playlist, other = service.playlists()
    retained = service.playlists()[0]
    children = service.children(playlist)
    assert titles(service.children(retained)) == titles(children)
    other_members = other.raw.items()
    server.calls.clear()

    service.remove_items_from_playlist(playlist, [children[1]])

    assert server.calls == [("DELETE", "/playlists/99/items/1002")]
    assert titles(service.children(retained)) == ["Movie 1", "Movie 3"]
    assert server.calls.count(("GET", "/playlists/99/items")) == 1
    assert [movie.title for movie in playlist.raw.items()] == ["Movie 1", "Movie 3"]
    assert server.members["100"] == [2, 3]
    assert other.raw.items() is other_members
    assert ("GET", "/playlists/100/items") not in server.calls

    server.calls.clear()
    service.add_items_to_playlist(playlist, [children[1]])
    assert server.calls == [("PUT", "/playlists/99/items")]
    assert [movie.title for movie in playlist.raw.items()] == ["Movie 1", "Movie 3", "Movie 2"]


async def wait_for(get_value, expected):
    actual = get_value()
    for _ in range(60):
        if actual == expected:
            return
        await asyncio.sleep(0.05)
        actual = get_value()
    assert actual == expected


def selected_title(app):
    selected = app.selected_media()
    return selected.title if selected is not None else None


def shown_titles(app):
    return [row.media.title for row in app.query_one("#media", ListView).children if isinstance(row, MediaRow)]


def press(app, key):
    # Dispatch the actual key binding, then wait for the expected rows/status.
    # Pilot.press can wait on a row pruned during asynchronous list replacement.
    app.post_message(Key(key, key if len(key) == 1 else None))


async def open_with_loading_row(app, server, open_view, expected):
    # Let the loading row settle before the fake server returns a response,
    # so Textual's loading and result renders do not race each other.
    gate = server.loading_gate = Event()
    try:
        open_view()
        await wait_for(lambda: isinstance(app.query_one("#media", ListView).highlighted_child, EmptyStateRow), True)
    finally:
        gate.set()
        server.loading_gate = None
    await wait_for(lambda: shown_titles(app), expected)
    await wait_for(lambda: selected_title(app), expected[0])


async def open_selected_playlist(app, server, expected):
    await open_with_loading_row(app, server, lambda: press(app, "enter"), expected)


def test_rename_updates_playlist_list_heading_and_status(plex, monkeypatch):
    service, server = plex
    monkeypatch.setattr(PlexTuiApp, "load_server", lambda self: None)

    async def run():
        app = PlexTuiApp()
        async with app.run_test():
            app.config = service.config
            app.service = service
            await open_with_loading_row(app, server, app.open_playlists, ["Old", "Other"])
            parent = app.current_browse_state()

            async def rename(input_title, expected_title):
                press(app, "e")
                await wait_for(lambda: app.input_mode, "playlist_rename")
                app.query_one("#search", Input).value = input_title
                press(app, "enter")
                await wait_for(lambda: str(app.query_one("#status").content),
                               f"Renamed playlist to {expected_title}")
                assert titles(parent.items) == [expected_title, "Other"]

            await rename("New  List", "New List")
            await wait_for(lambda: selected_title(app), "New List")
            assert ("GET", "/playlists/99/items") not in server.calls

            await open_selected_playlist(app, server, ["Movie 1", "Movie 2", "Movie 3"])
            assert app.media_title_text() == "New List"
            await rename("Final  List", "Final List")
            assert app.media_title_text() == "Final List"

    asyncio.run(run())


def test_back_and_reopen_after_removal_reads_current_membership(plex, monkeypatch):
    service, server = plex
    monkeypatch.setattr(PlexTuiApp, "load_server", lambda self: None)

    async def run():
        app = PlexTuiApp()
        async with app.run_test():
            app.config = service.config
            app.service = service
            await open_with_loading_row(app, server, app.open_playlists, ["Old", "Other"])
            playlist = app.selected_media()

            await open_selected_playlist(app, server, ["Movie 1", "Movie 2", "Movie 3"])
            press(app, "down")
            await wait_for(lambda: selected_title(app), "Movie 2")
            press(app, "backspace")
            await wait_for(lambda: shown_titles(app), ["Movie 1", "Movie 3"])
            assert ("DELETE", "/playlists/99/items/1002") in server.calls

            press(app, "escape")
            await wait_for(lambda: shown_titles(app), ["Old", "Other"])
            await wait_for(lambda: selected_title(app), "Old")
            assert app.selected_media() is playlist
            await open_selected_playlist(app, server, ["Movie 1", "Movie 3"])
            assert server.calls.count(("GET", "/playlists/99/items")) == 2

            # The post-playback refresh worker uses the same playlist context.
            server.members["99"] = [3]
            worker = app.refresh_current_browse_state(selected_key="3")
            await worker.wait()
            await wait_for(lambda: shown_titles(app), ["Movie 3"])
            assert server.calls.count(("GET", "/playlists/99/items")) == 3

            press(app, "escape")
            await wait_for(lambda: shown_titles(app), ["Old", "Other"])
            press(app, "down")
            await wait_for(lambda: selected_title(app), "Other")
            await open_selected_playlist(app, server, ["Movie 2", "Movie 3"])

    asyncio.run(run())

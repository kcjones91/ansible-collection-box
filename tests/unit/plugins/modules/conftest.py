# -*- coding: utf-8 -*-
# Copyright (c) 2026 Kyle Jones
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function


__metaclass__ = type

import json

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

from ansible.module_utils.testing import patch_module_args


box_sdk_gen = pytest.importorskip("box_sdk_gen")
from box_sdk_gen.schemas.folder_full import FolderFull  # noqa: E402


def make_folder(folder_id, name, description="", parent_id="0", count=0):
    """A real SDK FolderFull, so folder_to_dict is exercised for real."""
    return FolderFull.from_dict(
        {
            "id": folder_id,
            "type": "folder",
            "name": name,
            "description": description,
            "created_at": "2026-12-02T18:00:00-08:00",
            "modified_at": "2026-12-02T18:00:00-08:00",
            "parent": {"id": parent_id, "type": "folder", "name": "parent"},
            "item_collection": {"total_count": count, "entries": []},
        },
    )


def entry(item_id, name, item_type="folder"):
    return SimpleNamespace(id=item_id, name=name, type=item_type)


def page(entries, next_marker=None):
    return SimpleNamespace(entries=entries, next_marker=next_marker)


@pytest.fixture
def client(monkeypatch):
    """A mocked BoxClient injected into every module."""
    mock = MagicMock()
    for mod in ("file", "file_info", "folder", "folder_info", "shared_link"):
        monkeypatch.setattr(
            "ansible_collections.kcjones91.box.plugins.modules.%s.get_client" % mod,
            lambda module: mock,
        )
    return mock


@pytest.fixture
def run_module(capsys):
    """Run a module's main() with args; return its parsed JSON result."""

    def _run(main, args):
        args = dict(args)
        args.setdefault("developer_token", "test-token")
        with patch_module_args(args):
            with pytest.raises(SystemExit):
                main()
        return json.loads(capsys.readouterr().out)

    return _run


class FakeTree:
    """A tiny in-memory Box folder tree wired into a mocked client.

    ``folders`` maps a folder ID to the entries inside it. get_folder_items() lists them
    and create_folder() adds to them, so tests can walk paths several levels deep.
    """

    def __init__(self, client):
        """Start with an empty root and hook the client's folder calls."""
        self.folders = {"0": []}
        self.next_id = 100
        self.created = []
        client.folders.get_folder_items.side_effect = self.get_folder_items
        client.folders.create_folder.side_effect = self.create_folder

    def add_folder(self, parent_id, name):
        """Add a folder under parent_id and return its ID."""
        folder_id = str(self.next_id)
        self.next_id += 1
        self.folders[parent_id].append(entry(folder_id, name, "folder"))
        self.folders[folder_id] = []
        return folder_id

    def add_file(self, parent_id, item):
        """Add a file object (anything with id, name, type) under parent_id."""
        self.folders[parent_id].append(item)

    def get_folder_items(self, folder_id, **kwargs):
        """Mimic FoldersManager.get_folder_items with a single page."""
        return page(list(self.folders[folder_id]))

    def create_folder(self, name, parent):
        """Mimic FoldersManager.create_folder and record the call."""
        folder_id = self.add_folder(parent.id, name)
        self.created.append((parent.id, name))
        return make_folder(folder_id, name, parent_id=parent.id)


@pytest.fixture
def tree(client):
    """A FakeTree attached to the mocked client."""
    return FakeTree(client)

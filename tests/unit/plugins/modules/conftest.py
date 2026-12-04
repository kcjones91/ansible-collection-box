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
    """A mocked BoxClient injected into both modules."""
    mock = MagicMock()
    for mod in ("file", "file_info", "folder", "folder_info"):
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

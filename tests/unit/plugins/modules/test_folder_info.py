# -*- coding: utf-8 -*-
# Copyright (c) 2026 Kyle Jones
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function


__metaclass__ = type

from box_sdk_gen.schemas.file_full import FileFull
from box_sdk_gen.schemas.folder_mini import FolderMini

from ansible_collections.kcjones91.box.plugins.modules import folder_info

from .conftest import entry, make_folder, page


def test_root_is_default(client, run_module):
    client.folders.get_folder_by_id.return_value = make_folder("0", "All Files")
    client.folders.get_folder_items.return_value = page(
        [
            FolderMini(id="1", name="drafts"),
            FileFull.from_dict({"id": "2", "type": "file", "name": "q4.pdf"}),
        ],
    )

    result = run_module(folder_info.main, {})

    assert result["changed"] is False
    assert result["exists"] is True
    client.folders.get_folder_by_id.assert_called_once_with("0")
    assert result["contents"] == [
        {"id": "1", "name": "drafts", "type": "folder"},
        {"id": "2", "name": "q4.pdf", "type": "file"},
    ]


def test_lookup_by_name_not_found(client, run_module):
    client.folders.get_folder_items.return_value = page([entry("9", "Other")])

    result = run_module(folder_info.main, {"name": "Reports"})

    assert result["exists"] is False
    assert result["folder"] == {}
    client.folders.get_folder_by_id.assert_not_called()


def test_lookup_by_name_without_items(client, run_module):
    client.folders.get_folder_items.return_value = page([entry("42", "Reports")])
    client.folders.get_folder_by_id.return_value = make_folder("42", "Reports", count=3)

    result = run_module(folder_info.main, {"name": "Reports", "list_items": False})

    assert result["folder"]["id"] == "42"
    assert result["folder"]["item_count"] == 3
    assert result["contents"] == []


def test_folder_id_and_name_are_exclusive(client, run_module):
    result = run_module(folder_info.main, {"folder_id": "1", "name": "x"})

    assert result["failed"] is True
    assert "mutually exclusive" in result["msg"]

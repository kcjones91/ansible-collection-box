# -*- coding: utf-8 -*-
# Copyright (c) 2026 Kyle Jones
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

from __future__ import absolute_import, division, print_function


__metaclass__ = type

from ansible_collections.kcjones91.box.plugins.modules import folder

from .conftest import entry, make_folder, page


def test_creates_missing_folder(client, run_module):
    client.folders.get_folder_items.return_value = page([entry("9", "Other")])
    client.folders.create_folder.return_value = make_folder("42", "Reports")

    result = run_module(folder.main, {"name": "Reports"})

    assert result["changed"] is True
    assert result["folder"]["id"] == "42"
    assert client.folders.create_folder.call_args.args[0] == "Reports"
    assert client.folders.create_folder.call_args.args[1].id == "0"


def test_existing_folder_is_unchanged(client, run_module):
    client.folders.get_folder_items.return_value = page([entry("42", "reports")])
    client.folders.get_folder_by_id.return_value = make_folder("42", "reports")

    result = run_module(folder.main, {"name": "Reports"})

    assert result["changed"] is False
    client.folders.create_folder.assert_not_called()


def test_matches_across_pages(client, run_module):
    client.folders.get_folder_items.side_effect = [
        page([entry("1", "a")], next_marker="m1"),
        page([entry("42", "Reports")]),
    ]
    client.folders.get_folder_by_id.return_value = make_folder("42", "Reports")

    result = run_module(folder.main, {"name": "Reports"})

    assert result["changed"] is False
    assert client.folders.get_folder_items.call_args.kwargs["marker"] == "m1"


def test_files_with_same_name_are_ignored(client, run_module):
    client.folders.get_folder_items.return_value = page([entry("7", "Reports", "file")])
    client.folders.create_folder.return_value = make_folder("42", "Reports")

    result = run_module(folder.main, {"name": "Reports"})

    assert result["changed"] is True


def test_check_mode_does_not_create(client, run_module):
    client.folders.get_folder_items.return_value = page([])

    result = run_module(folder.main, {"name": "Reports", "_ansible_check_mode": True})

    assert result["changed"] is True
    client.folders.create_folder.assert_not_called()


def test_updates_description(client, run_module):
    client.folders.get_folder_items.return_value = page([entry("42", "Reports")])
    client.folders.get_folder_by_id.return_value = make_folder("42", "Reports", "old")
    client.folders.update_folder_by_id.return_value = make_folder("42", "Reports", "new")

    result = run_module(folder.main, {"name": "Reports", "description": "new"})

    assert result["changed"] is True
    assert result["folder"]["description"] == "new"


def test_absent_deletes(client, run_module):
    client.folders.get_folder_items.return_value = page([entry("42", "scratch")])
    client.folders.get_folder_by_id.return_value = make_folder("42", "scratch")

    result = run_module(
        folder.main,
        {"name": "scratch", "state": "absent", "recursive": True},
    )

    assert result["changed"] is True
    client.folders.delete_folder_by_id.assert_called_once_with("42", recursive=True)


def test_absent_when_missing_is_unchanged(client, run_module):
    client.folders.get_folder_items.return_value = page([])

    result = run_module(folder.main, {"name": "scratch", "state": "absent"})

    assert result["changed"] is False
    client.folders.delete_folder_by_id.assert_not_called()


def test_absent_check_mode_does_not_delete(client, run_module):
    client.folders.get_folder_items.return_value = page([entry("42", "scratch")])
    client.folders.get_folder_by_id.return_value = make_folder("42", "scratch")

    result = run_module(
        folder.main,
        {"name": "scratch", "state": "absent", "_ansible_check_mode": True},
    )

    assert result["changed"] is True
    client.folders.delete_folder_by_id.assert_not_called()

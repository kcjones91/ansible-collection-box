# -*- coding: utf-8 -*-
# Copyright (c) 2026 Kyle Jones
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Unit tests for renaming and moving folders and files."""

from __future__ import absolute_import, division, print_function


__metaclass__ = type

import pytest

from box_sdk_gen.schemas.file_full import FileFull

from ansible_collections.kcjones91.box.plugins.modules import file as file_module
from ansible_collections.kcjones91.box.plugins.modules import folder

from .conftest import entry, make_folder


def box_file(file_id, name, parent_id="0"):
    """Build a real SDK FileFull."""
    return FileFull.from_dict(
        {
            "id": file_id,
            "type": "file",
            "name": name,
            "sha1": "0" * 40,
            "size": 1,
            "parent": {"id": parent_id, "type": "folder"},
            "file_version": {"id": "v1", "type": "file_version"},
        },
    )


@pytest.fixture
def folder_api(client):
    """Make folder reads and updates return folders reflecting the requested change."""
    client.folders.get_folder_by_id.side_effect = lambda folder_id: make_folder(folder_id, "f")

    def update(folder_id, **changes):
        parent = changes.get("parent")
        return make_folder(
            folder_id,
            changes.get("name") or "unchanged",
            description=changes.get("description") or "",
            parent_id=parent.id if parent else "0",
        )

    client.folders.update_folder_by_id.side_effect = update


@pytest.fixture
def file_api(client):
    """Make file reads and updates return files reflecting the requested change."""
    client.files.get_file_by_id.side_effect = lambda file_id: box_file(file_id, "f")

    def update(file_id, **changes):
        parent = changes.get("parent")
        return box_file(file_id, changes.get("name") or "unchanged", parent.id if parent else "0")

    client.files.update_file_by_id.side_effect = update


# ---- folder ---------------------------------------------------------------


def test_folder_rename_in_place(client, run_module, tree, folder_api):
    reports = tree.add_folder("0", "Reports")
    drafts = tree.add_folder(reports, "Drafts")

    result = run_module(folder.main, {"path": "/Reports/Drafts", "new_name": "Final"})

    assert result["changed"] is True
    client.folders.update_folder_by_id.assert_called_once_with(drafts, name="Final")
    assert result["folder"]["name"] == "Final"


def test_folder_move_by_path(client, run_module, tree, folder_api):
    reports = tree.add_folder("0", "Reports")
    year = tree.add_folder(reports, "2025")
    archive = tree.add_folder("0", "Archive")

    result = run_module(folder.main, {"path": "/Reports/2025", "new_parent_path": "/Archive"})

    assert result["changed"] is True
    args, kwargs = client.folders.update_folder_by_id.call_args
    assert args == (year,)
    assert kwargs["name"] is None
    assert kwargs["parent"].id == archive


def test_folder_move_by_parent_id(client, run_module, tree, folder_api):
    year = tree.add_folder("0", "2025")
    archive = tree.add_folder("0", "Archive")

    result = run_module(folder.main, {"name": "2025", "new_parent_id": archive})

    assert result["changed"] is True
    assert client.folders.update_folder_by_id.call_args.kwargs["parent"].id == archive
    assert client.folders.update_folder_by_id.call_args.args == (year,)


def test_folder_already_moved_is_unchanged(client, run_module, tree, folder_api):
    archive = tree.add_folder("0", "Archive")
    tree.add_folder(archive, "2025")
    tree.add_folder("0", "Reports")

    result = run_module(folder.main, {"path": "/Reports/2025", "new_parent_path": "/Archive"})

    assert result["changed"] is False
    client.folders.update_folder_by_id.assert_not_called()


def test_folder_case_only_rename_is_a_change(client, run_module, tree, folder_api):
    drafts = tree.add_folder("0", "Drafts")

    result = run_module(folder.main, {"path": "/Drafts", "new_name": "drafts"})

    assert result["changed"] is True
    client.folders.update_folder_by_id.assert_called_once_with(drafts, name="drafts")


def test_folder_rename_to_same_name_is_unchanged(client, run_module, tree, folder_api):
    tree.add_folder("0", "Drafts")

    result = run_module(folder.main, {"path": "/Drafts", "new_name": "Drafts"})

    assert result["changed"] is False
    client.folders.update_folder_by_id.assert_not_called()


def test_folder_move_conflict_fails(client, run_module, tree, folder_api):
    tree.add_folder("0", "Drafts")
    tree.add_folder("0", "Final")

    result = run_module(folder.main, {"path": "/Drafts", "new_name": "Final"})

    assert result["failed"] is True
    assert "already exists at the destination" in result["msg"]
    client.folders.update_folder_by_id.assert_not_called()


def test_folder_move_with_nothing_anywhere_fails(client, run_module, tree, folder_api):
    result = run_module(folder.main, {"path": "/Drafts", "new_name": "Final"})

    assert result["failed"] is True
    assert "does not exist, and nothing named 'Final'" in result["msg"]


def test_folder_move_to_missing_destination_needs_parents(client, run_module, tree, folder_api):
    tree.add_folder("0", "2025")

    result = run_module(folder.main, {"path": "/2025", "new_parent_path": "/Archive/Old"})

    assert result["failed"] is True
    assert "Set parents=true" in result["msg"]
    assert tree.created == []


def test_folder_move_with_parents_creates_destination(client, run_module, tree, folder_api):
    year = tree.add_folder("0", "2025")

    result = run_module(
        folder.main,
        {"path": "/2025", "new_parent_path": "/Archive/Old", "parents": True},
    )

    assert result["changed"] is True
    assert [name for dummy, name in tree.created] == ["Archive", "Old"]
    assert client.folders.update_folder_by_id.call_args.args == (year,)


def test_folder_move_in_check_mode_changes_nothing(client, run_module, tree, folder_api):
    tree.add_folder("0", "Drafts")

    result = run_module(
        folder.main,
        {"path": "/Drafts", "new_name": "Final", "_ansible_check_mode": True},
    )

    assert result["changed"] is True
    assert result["folder"]["name"] == "Final"
    client.folders.update_folder_by_id.assert_not_called()


@pytest.mark.parametrize(
    "args, message",
    [
        ({"path": "/a", "new_name": "b", "state": "absent"}, "require state=present"),
        ({"path": "/a", "new_parent_id": "1", "new_parent_path": "/b"}, "mutually exclusive"),
    ],
)
def test_folder_move_rejects_bad_arguments(client, run_module, tree, args, message):
    result = run_module(folder.main, args)

    assert result["failed"] is True
    assert message in result["msg"]


# ---- file -----------------------------------------------------------------


def test_file_rename(client, run_module, tree, file_api):
    tree.add_file("0", entry("9", "draft.pdf", "file"))

    result = run_module(file_module.main, {"path": "/draft.pdf", "new_name": "final.pdf"})

    assert result["changed"] is True
    assert result["action"] == "moved"
    client.files.update_file_by_id.assert_called_once_with("9", name="final.pdf")


def test_file_move_by_path(client, run_module, tree, file_api):
    reports = tree.add_folder("0", "Reports")
    tree.add_file(reports, entry("9", "q3.pdf", "file"))
    archive = tree.add_folder("0", "Archive")

    result = run_module(
        file_module.main,
        {"path": "/Reports/q3.pdf", "new_parent_path": "/Archive"},
    )

    assert result["action"] == "moved"
    assert client.files.update_file_by_id.call_args.kwargs["parent"].id == archive


def test_file_already_moved_is_unchanged(client, run_module, tree, file_api):
    tree.add_folder("0", "Reports")
    archive = tree.add_folder("0", "Archive")
    tree.add_file(archive, entry("9", "q3.pdf", "file"))

    result = run_module(
        file_module.main,
        {"path": "/Reports/q3.pdf", "new_parent_path": "/Archive"},
    )

    assert result["changed"] is False
    assert result["action"] == "none"
    client.files.update_file_by_id.assert_not_called()


def test_file_move_in_check_mode_changes_nothing(client, run_module, tree, file_api):
    tree.add_file("0", entry("9", "draft.pdf", "file"))

    result = run_module(
        file_module.main,
        {"path": "/draft.pdf", "new_name": "final.pdf", "_ansible_check_mode": True},
    )

    assert result["action"] == "moved"
    assert result["file"]["name"] == "final.pdf"
    client.files.update_file_by_id.assert_not_called()


@pytest.mark.parametrize(
    "args, message",
    [
        ({"src": "/tmp/x", "path": "/a.txt", "new_name": "b.txt"}, "mutually exclusive"),
        ({"path": "/a.txt"}, "src is missing"),
        ({"new_name": "b.txt"}, "current name or path"),
        ({"path": "/a.txt", "new_name": "b.txt", "state": "absent"}, "require state=present"),
    ],
)
def test_file_move_rejects_bad_arguments(client, run_module, tree, args, message):
    result = run_module(file_module.main, args)

    assert result["failed"] is True
    assert message in result["msg"]

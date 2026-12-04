# -*- coding: utf-8 -*-
# Copyright (c) 2026 Kyle Jones
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Unit tests for addressing folders and files by path."""

from __future__ import absolute_import, division, print_function


__metaclass__ = type

import hashlib

import pytest

from box_sdk_gen.schemas.file_full import FileFull
from box_sdk_gen.schemas.files import Files

from ansible_collections.kcjones91.box.plugins.modules import file as file_module
from ansible_collections.kcjones91.box.plugins.modules import file_info, folder, folder_info

from .conftest import make_folder


CONTENT = b"path test\n"
CONTENT_SHA1 = hashlib.sha1(CONTENT).hexdigest()


def box_file(file_id, name, parent_id, sha1=CONTENT_SHA1):
    """Build a real SDK FileFull."""
    return FileFull.from_dict(
        {
            "id": file_id,
            "type": "file",
            "name": name,
            "sha1": sha1,
            "size": len(CONTENT),
            "parent": {"id": parent_id, "type": "folder"},
            "file_version": {"id": "v1", "type": "file_version"},
        },
    )


@pytest.fixture
def folder_lookup(client):
    """Make get_folder_by_id return a folder with the requested ID."""
    client.folders.get_folder_by_id.side_effect = lambda folder_id: make_folder(folder_id, "f")


@pytest.fixture
def src(tmp_path):
    """A local file with known content."""
    path = tmp_path / "local-name.txt"
    path.write_bytes(CONTENT)
    return str(path)


# ---- folder ---------------------------------------------------------------


def test_folder_existing_path_is_unchanged(client, run_module, tree, folder_lookup):
    reports = tree.add_folder("0", "Reports")
    year = tree.add_folder(reports, "2026")

    result = run_module(folder.main, {"path": "/reports/2026"})

    assert result["changed"] is False
    assert result["folder"]["id"] == year
    assert tree.created == []


def test_folder_path_creates_missing_leaf(client, run_module, tree):
    reports = tree.add_folder("0", "Reports")

    result = run_module(folder.main, {"path": "Reports/2026/"})

    assert result["changed"] is True
    assert tree.created == [(reports, "2026")]


def test_folder_missing_parent_fails_without_parents(client, run_module, tree):
    result = run_module(folder.main, {"path": "/Reports/2026"})

    assert result["failed"] is True
    assert "Set parents=true" in result["msg"]
    assert tree.created == []


def test_folder_parents_creates_every_missing_folder(client, run_module, tree):
    result = run_module(folder.main, {"path": "/Reports/2026/Q4", "parents": True})

    assert result["changed"] is True
    assert [name for dummy, name in tree.created] == ["Reports", "2026", "Q4"]
    assert result["folder"]["name"] == "Q4"


def test_folder_parents_in_check_mode_creates_nothing(client, run_module, tree):
    result = run_module(
        folder.main,
        {"path": "/Reports/2026", "parents": True, "_ansible_check_mode": True},
    )

    assert result["changed"] is True
    assert result["folder"]["parent_id"] is None
    assert tree.created == []


def test_folder_absent_with_missing_parent_is_unchanged(client, run_module, tree):
    result = run_module(folder.main, {"path": "/Reports/2026", "state": "absent"})

    assert result["changed"] is False
    client.folders.delete_folder_by_id.assert_not_called()


def test_folder_absent_by_path_deletes(client, run_module, tree, folder_lookup):
    reports = tree.add_folder("0", "Reports")
    year = tree.add_folder(reports, "2026")

    result = run_module(folder.main, {"path": "/Reports/2026", "state": "absent"})

    assert result["changed"] is True
    client.folders.delete_folder_by_id.assert_called_once_with(year, recursive=False)


@pytest.mark.parametrize(
    "args, message",
    [
        ({"path": "/Reports", "name": "x"}, "mutually exclusive"),
        ({"path": "/Reports", "parent_id": "5"}, "mutually exclusive"),
        ({"path": "/Reports//2026"}, "empty name"),
        ({"path": "/Reports/../x"}, "relative paths"),
        ({"path": "/"}, "names the root folder"),
        ({}, "one of the following is required: name, path"),
    ],
)
def test_folder_rejects_bad_arguments(client, run_module, tree, args, message):
    result = run_module(folder.main, args)

    assert result["failed"] is True
    assert message in result["msg"]


# ---- folder_info ------------------------------------------------------------


def test_folder_info_root_path(client, run_module, tree, folder_lookup):
    result = run_module(folder_info.main, {"path": "/", "list_items": False})

    assert result["exists"] is True
    client.folders.get_folder_by_id.assert_called_once_with("0")


def test_folder_info_nested_path(client, run_module, tree, folder_lookup):
    reports = tree.add_folder("0", "Reports")
    year = tree.add_folder(reports, "2026")

    result = run_module(folder_info.main, {"path": "/Reports/2026", "list_items": False})

    assert result["exists"] is True
    assert result["folder"]["id"] == year


def test_folder_info_missing_parent_reports_not_found(client, run_module, tree):
    result = run_module(folder_info.main, {"path": "/Nope/2026"})

    assert result["exists"] is False
    assert result["folder"] == {}


# ---- file -------------------------------------------------------------------


def test_file_upload_to_path_uses_path_name_and_creates_parents(client, run_module, tree, src):
    client.uploads.upload_file.return_value = Files(entries=[box_file("9", "q4.txt", "101")])

    result = run_module(
        file_module.main,
        {"src": src, "path": "/Reports/2026/q4.txt", "parents": True},
    )

    assert result["changed"] is True
    assert result["action"] == "uploaded"
    assert [name for dummy, name in tree.created] == ["Reports", "2026"]
    attributes = client.uploads.upload_file.call_args.args[0]
    assert attributes.name == "q4.txt"
    year_id = next(e.id for items in tree.folders.values() for e in items if e.name == "2026")
    assert attributes.parent.id == year_id


def test_file_bad_src_never_creates_folders(client, run_module, tree, tmp_path):
    result = run_module(
        file_module.main,
        {"src": str(tmp_path / "missing.txt"), "path": "/Reports/q4.txt", "parents": True},
    )

    assert result["failed"] is True
    assert "does not exist" in result["msg"]
    assert tree.created == []


def test_file_unchanged_at_path(client, run_module, tree, src):
    reports = tree.add_folder("0", "Reports")
    tree.add_file(reports, box_file("9", "q4.txt", reports))
    client.files.get_file_by_id.return_value = box_file("9", "q4.txt", reports)

    result = run_module(file_module.main, {"src": src, "path": "/Reports/q4.txt"})

    assert result["changed"] is False
    assert result["action"] == "none"
    client.uploads.upload_file.assert_not_called()


def test_file_absent_by_path(client, run_module, tree):
    reports = tree.add_folder("0", "Reports")
    tree.add_file(reports, box_file("9", "q4.txt", reports))
    client.files.get_file_by_id.return_value = box_file("9", "q4.txt", reports)

    result = run_module(file_module.main, {"path": "/Reports/q4.txt", "state": "absent"})

    assert result["action"] == "deleted"
    client.files.delete_file_by_id.assert_called_once_with("9")


def test_file_absent_with_missing_parent_is_unchanged(client, run_module, tree):
    result = run_module(file_module.main, {"path": "/Nope/q4.txt", "state": "absent"})

    assert result["changed"] is False
    client.files.delete_file_by_id.assert_not_called()


def test_file_absent_requires_name_or_path(client, run_module):
    result = run_module(file_module.main, {"state": "absent"})

    assert result["failed"] is True
    assert "name, path" in result["msg"]


# ---- file_info ----------------------------------------------------------------


def test_file_info_by_path(client, run_module, tree):
    reports = tree.add_folder("0", "Reports")
    tree.add_file(reports, box_file("9", "q4.txt", reports))
    client.files.get_file_by_id.return_value = box_file("9", "q4.txt", reports)

    result = run_module(file_info.main, {"path": "/REPORTS/Q4.TXT"})

    assert result["exists"] is True
    assert result["file"]["id"] == "9"


def test_file_info_missing_parent_reports_not_found(client, run_module, tree):
    result = run_module(file_info.main, {"path": "/Nope/q4.txt"})

    assert result["exists"] is False
    client.files.get_file_by_id.assert_not_called()

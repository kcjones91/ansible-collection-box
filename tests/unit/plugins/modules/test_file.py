# -*- coding: utf-8 -*-
# Copyright (c) 2026 Kyle Jones
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Unit tests for the kcjones91.box.file module."""

from __future__ import absolute_import, division, print_function


__metaclass__ = type

import hashlib

import pytest

from box_sdk_gen.schemas.file_full import FileFull
from box_sdk_gen.schemas.files import Files

from ansible_collections.kcjones91.box.plugins.modules import file as file_module

from .conftest import entry, page


CONTENT = b"quarterly numbers\n"
CONTENT_SHA1 = hashlib.sha1(CONTENT).hexdigest()


def box_file(file_id="5", name="q4.pdf", sha1=CONTENT_SHA1, size=len(CONTENT)):
    """Build a real SDK FileFull, as Box returns it."""
    return FileFull.from_dict(
        {
            "id": file_id,
            "type": "file",
            "name": name,
            "sha1": sha1,
            "size": size,
            "parent": {"id": "0", "type": "folder"},
            "file_version": {"id": "v1", "type": "file_version"},
        },
    )


@pytest.fixture
def src(tmp_path):
    """A local file with known content."""
    path = tmp_path / "q4.pdf"
    path.write_bytes(CONTENT)
    return str(path)


def test_uploads_missing_file(client, run_module, src):
    client.folders.get_folder_items.return_value = page([])
    client.uploads.upload_file.return_value = Files(entries=[box_file()])

    result = run_module(file_module.main, {"src": src})

    assert result["changed"] is True
    assert result["action"] == "uploaded"
    assert result["file"]["id"] == "5"
    attributes = client.uploads.upload_file.call_args.args[0]
    assert attributes.name == "q4.pdf"
    assert attributes.parent.id == "0"


def test_name_overrides_basename(client, run_module, src):
    client.folders.get_folder_items.return_value = page([])
    client.uploads.upload_file.return_value = Files(entries=[box_file(name="final.pdf")])

    run_module(file_module.main, {"src": src, "name": "final.pdf", "parent_id": "42"})

    attributes = client.uploads.upload_file.call_args.args[0]
    assert attributes.name == "final.pdf"
    assert attributes.parent.id == "42"


def test_unchanged_file_is_not_uploaded(client, run_module, src):
    client.folders.get_folder_items.return_value = page([box_file()])
    client.files.get_file_by_id.return_value = box_file()

    result = run_module(file_module.main, {"src": src})

    assert result["changed"] is False
    assert result["action"] == "none"
    client.uploads.upload_file.assert_not_called()
    client.uploads.upload_file_version.assert_not_called()


def test_changed_content_uploads_new_version(client, run_module, src):
    client.folders.get_folder_items.return_value = page([box_file(sha1="0" * 40)])
    client.uploads.upload_file_version.return_value = Files(entries=[box_file()])

    result = run_module(file_module.main, {"src": src})

    assert result["changed"] is True
    assert result["action"] == "new_version"
    assert client.uploads.upload_file_version.call_args.args[0] == "5"
    client.uploads.upload_file.assert_not_called()


def test_folder_with_same_name_is_not_a_match(client, run_module, src):
    client.folders.get_folder_items.return_value = page([entry("9", "q4.pdf", "folder")])
    client.uploads.upload_file.return_value = Files(entries=[box_file()])

    result = run_module(file_module.main, {"src": src})

    assert result["action"] == "uploaded"


def test_check_mode_upload_sends_nothing(client, run_module, src):
    client.folders.get_folder_items.return_value = page([])

    result = run_module(file_module.main, {"src": src, "_ansible_check_mode": True})

    assert result["changed"] is True
    assert result["file"]["sha1"] == CONTENT_SHA1
    client.uploads.upload_file.assert_not_called()


def test_check_mode_new_version_sends_nothing(client, run_module, src):
    client.folders.get_folder_items.return_value = page([box_file(sha1="0" * 40)])
    client.files.get_file_by_id.return_value = box_file(sha1="0" * 40)

    result = run_module(file_module.main, {"src": src, "_ansible_check_mode": True})

    assert result["action"] == "new_version"
    assert result["file"]["sha1"] == CONTENT_SHA1
    client.uploads.upload_file_version.assert_not_called()


def test_large_new_file_uses_chunked_upload(client, run_module, src, monkeypatch):
    monkeypatch.setattr(file_module, "SIMPLE_UPLOAD_LIMIT", 1)
    client.folders.get_folder_items.return_value = page([])
    client.chunked_uploads.upload_big_file.return_value = box_file()

    result = run_module(file_module.main, {"src": src})

    assert result["action"] == "uploaded"
    args = client.chunked_uploads.upload_big_file.call_args.args
    assert args[1:] == ("q4.pdf", len(CONTENT), "0")
    client.uploads.upload_file.assert_not_called()


def test_large_new_version_fails_without_changes(client, run_module, src, monkeypatch):
    monkeypatch.setattr(file_module, "SIMPLE_UPLOAD_LIMIT", 1)
    client.folders.get_folder_items.return_value = page([box_file(sha1="0" * 40)])

    result = run_module(file_module.main, {"src": src})

    assert result["failed"] is True
    assert "not supported yet" in result["msg"]
    client.uploads.upload_file_version.assert_not_called()


def test_missing_src_fails(client, run_module, tmp_path):
    result = run_module(file_module.main, {"src": str(tmp_path / "nope.pdf")})

    assert result["failed"] is True
    assert "does not exist" in result["msg"]


def test_absent_deletes(client, run_module):
    client.folders.get_folder_items.return_value = page([box_file()])
    client.files.get_file_by_id.return_value = box_file()

    result = run_module(file_module.main, {"name": "q4.pdf", "state": "absent"})

    assert result["action"] == "deleted"
    client.files.delete_file_by_id.assert_called_once_with("5")


def test_absent_when_missing_is_unchanged(client, run_module):
    client.folders.get_folder_items.return_value = page([])

    result = run_module(file_module.main, {"name": "q4.pdf", "state": "absent"})

    assert result["changed"] is False
    client.files.delete_file_by_id.assert_not_called()


def test_absent_requires_name(client, run_module):
    result = run_module(file_module.main, {"state": "absent"})

    assert result["failed"] is True
    assert "name" in result["msg"]

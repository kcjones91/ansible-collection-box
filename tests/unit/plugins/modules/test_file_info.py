# -*- coding: utf-8 -*-
# Copyright (c) 2026 Kyle Jones
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Unit tests for the kcjones91.box.file_info module."""

from __future__ import absolute_import, division, print_function


__metaclass__ = type

from box_sdk_gen import BoxAPIError
from box_sdk_gen.box.errors import RequestInfo, ResponseInfo
from box_sdk_gen.schemas.file_full import FileFull

from ansible_collections.kcjones91.box.plugins.modules import file_info

from .conftest import entry, page


SHA1 = "85136c79cbf9fe36bb9d05d0639c70c265c18d37"


def box_file(file_id="5", name="q4.pdf"):
    """Build a real SDK FileFull, as Box returns it."""
    return FileFull.from_dict(
        {
            "id": file_id,
            "type": "file",
            "name": name,
            "sha1": SHA1,
            "size": 482133,
            "parent": {"id": "42", "type": "folder"},
            "file_version": {"id": "v9", "type": "file_version"},
            "modified_at": "2026-12-02T18:00:00-08:00",
        },
    )


def not_found_error():
    """Build the BoxAPIError the SDK raises for a 404."""
    return BoxAPIError(
        message="Not Found",
        request_info=RequestInfo(
            method="GET",
            url="https://api.box.com/2.0/files/404",
            query_params={},
            headers={},
        ),
        response_info=ResponseInfo(status_code=404, headers={}, code="not_found"),
    )


def test_lookup_by_id(client, run_module):
    client.files.get_file_by_id.return_value = box_file()

    result = run_module(file_info.main, {"file_id": "5"})

    assert result["changed"] is False
    assert result["exists"] is True
    assert result["file"] == {
        "id": "5",
        "name": "q4.pdf",
        "parent_id": "42",
        "size": 482133,
        "sha1": SHA1,
        "version_id": "v9",
        "modified_at": "2026-12-02T18:00:00-08:00",
    }
    client.files.get_file_by_id.assert_called_once_with("5")
    client.folders.get_folder_items.assert_not_called()


def test_lookup_by_name(client, run_module):
    client.folders.get_folder_items.return_value = page([box_file()])
    client.files.get_file_by_id.return_value = box_file()

    result = run_module(file_info.main, {"name": "Q4.PDF", "parent_id": "42"})

    assert result["exists"] is True
    assert result["file"]["id"] == "5"
    assert client.folders.get_folder_items.call_args.args[0] == "42"


def test_folder_with_same_name_is_not_a_match(client, run_module):
    client.folders.get_folder_items.return_value = page([entry("9", "q4.pdf", "folder")])

    result = run_module(file_info.main, {"name": "q4.pdf"})

    assert result["exists"] is False
    assert result["file"] == {}
    client.files.get_file_by_id.assert_not_called()


def test_missing_name_reports_not_found(client, run_module):
    client.folders.get_folder_items.return_value = page([])

    result = run_module(file_info.main, {"name": "missing.pdf"})

    assert result["changed"] is False
    assert result["exists"] is False


def test_missing_id_fails_with_box_error(client, run_module):
    client.files.get_file_by_id.side_effect = not_found_error()

    result = run_module(file_info.main, {"file_id": "404"})

    assert result["failed"] is True
    assert "HTTP 404" in result["msg"]
    assert result["error_code"] == "not_found"


def test_file_id_or_name_is_required(client, run_module):
    result = run_module(file_info.main, {})

    assert result["failed"] is True
    assert "one of the following is required: file_id, name" in result["msg"]


def test_file_id_and_name_are_exclusive(client, run_module):
    result = run_module(file_info.main, {"file_id": "5", "name": "q4.pdf"})

    assert result["failed"] is True
    assert "mutually exclusive" in result["msg"]

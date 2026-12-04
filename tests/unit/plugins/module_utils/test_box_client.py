# -*- coding: utf-8 -*-
# Copyright (c) 2026 Kyle Jones
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Unit tests for the shared Box client helpers."""

from __future__ import absolute_import, division, print_function


__metaclass__ = type

import pytest

from ansible_collections.kcjones91.box.plugins.module_utils import box_client


box_sdk_gen = pytest.importorskip("box_sdk_gen")


class FailJson(Exception):
    """Raised by FakeModule.fail_json so tests can inspect the message."""


class FakeModule:
    """The parts of AnsibleModule that get_client uses."""

    def __init__(self, **params):
        """Store params with every auth option defaulting to None."""
        self.params = dict.fromkeys(box_client.box_auth_argument_spec(), None)
        self.params.update(params)

    def fail_json(self, **kwargs):
        """Raise instead of exiting."""
        raise FailJson(kwargs["msg"])


def fail_message(**params):
    """Return the failure message get_client produces for params."""
    with pytest.raises(FailJson) as err:
        box_client.get_client(FakeModule(**params))
    return str(err.value)


def test_no_credentials_explains_both_methods():
    msg = fail_message()
    assert "No Box credentials found" in msg
    assert "BOX_DEVELOPER_TOKEN" in msg
    assert "client_id" in msg


def test_developer_token_builds_client():
    client = box_client.get_client(FakeModule(developer_token="abc"))
    assert isinstance(client, box_sdk_gen.BoxClient)


def test_explicit_developer_token_method_requires_token():
    msg = fail_message(auth_method="developer_token")
    assert "requires developer_token" in msg


def test_ccg_inferred_from_client_id_reports_missing_secret():
    msg = fail_message(client_id="id")
    assert "client_secret" in msg


def test_ccg_requires_enterprise_or_user():
    msg = fail_message(client_id="id", client_secret="secret")
    assert "enterprise_id or user_id" in msg


def test_ccg_builds_client():
    client = box_client.get_client(
        FakeModule(client_id="id", client_secret="secret", enterprise_id="123"),
    )
    assert isinstance(client, box_sdk_gen.BoxClient)


def test_developer_token_wins_when_both_are_set():
    client = box_client.get_client(
        FakeModule(developer_token="abc", client_id="id", client_secret="secret"),
    )
    assert isinstance(client.auth, box_sdk_gen.BoxDeveloperTokenAuth)


def test_sdk_error_shows_only_the_message():
    err = box_sdk_gen.BoxSDKError(message="Developer token has expired. Please provide a new one.")
    with pytest.raises(FailJson) as raised:
        box_client.fail_from_box_error(FakeModule(), err, "reading folder")
    assert str(raised.value) == (
        "Box SDK error while reading folder: Developer token has expired. Please provide a new one."
    )


@pytest.mark.parametrize(
    "path, names",
    [
        ("/", []),
        ("", []),
        ("/Reports", ["Reports"]),
        ("Reports/2026", ["Reports", "2026"]),
        ("/Reports/2026/", ["Reports", "2026"]),
        ("/Q4 report/notes.txt", ["Q4 report", "notes.txt"]),
    ],
)
def test_split_box_path(path, names):
    assert box_client.split_box_path(path) == names


@pytest.mark.parametrize(
    "path, message",
    [
        ("/a//b", "empty name"),
        ("/a/./b", "relative paths"),
        ("/a/../b", "relative paths"),
        ("/a/ b", "spaces"),
        ("/a/b ", "spaces"),
    ],
)
def test_split_box_path_rejects_impossible_paths(path, message):
    with pytest.raises(ValueError, match=message):
        box_client.split_box_path(path)

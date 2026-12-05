# -*- coding: utf-8 -*-
# Copyright (c) 2026 Okhai Omotuebe
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Unit tests for the kcjones91.box.shared_link module."""

from __future__ import absolute_import, division, print_function


__metaclass__ = type

from datetime import datetime, timezone

import pytest

from box_sdk_gen import BoxAPIError
from box_sdk_gen.box.errors import RequestInfo, ResponseInfo
from box_sdk_gen.internal.null_value import NullValue
from box_sdk_gen.schemas.file_full import FileFull
from box_sdk_gen.schemas.folder_full import FolderFull

from ansible_collections.kcjones91.box.plugins.modules import shared_link

from .conftest import entry


URL = "https://app.box.com/s/abc123"


def link(
    access="open",
    can_download=True,
    can_preview=True,
    can_edit=False,
    password=False,
    unshared_at=None,
    vanity_name=None,
    with_otp=True,
):
    """Build the shared_link part of a Box API response.

    with_otp=False leaves out one_time_passcode, which makes the SDK keep the link as a
    plain dict instead of an object; real responses can come back either way.
    """
    data = {
        "url": URL,
        "download_url": "https://app.box.com/shared/static/abc123.pdf",
        "vanity_url": None,
        "vanity_name": vanity_name,
        "access": access,
        "effective_access": access,
        "effective_permission": "can_download" if can_download else "can_preview",
        "is_password_enabled": password,
        "download_count": 3,
        "preview_count": 7,
        "unshared_at": unshared_at,
        "permissions": {
            "can_download": can_download,
            "can_preview": can_preview,
            "can_edit": can_edit,
        },
    }
    if with_otp:
        data["one_time_passcode"] = {"mode": "none"}
    return data


def box_file(shared=None, file_id="5"):
    """A real SDK FileFull, as the shared link endpoints return it."""
    return FileFull.from_dict({"id": file_id, "type": "file", "shared_link": shared})


def box_folder(shared=None, folder_id="42"):
    """A real SDK FolderFull, as the shared link endpoints return it."""
    return FolderFull.from_dict({"id": folder_id, "type": "folder", "shared_link": shared})


def api_error(status=404, code="not_found", message="Not Found"):
    """Build the BoxAPIError the SDK raises for a failed request."""
    return BoxAPIError(
        message=message,
        request_info=RequestInfo(
            method="GET",
            url="https://api.box.com/2.0/files/5",
            query_params={},
            headers={},
        ),
        response_info=ResponseInfo(status_code=status, headers={}, code=code),
    )


@pytest.fixture
def files(client):
    """The mocked shared_links_files manager."""
    return client.shared_links_files


@pytest.fixture
def folders(client):
    """The mocked shared_links_folders manager."""
    return client.shared_links_folders


def visible(result):
    """Return the result as users see it, without the keys Ansible strips internally.

    ``_ansible_new_secrets`` lists no_log values so the controller can mask them; it never
    reaches task output.
    """
    return dict((k, v) for k, v in result.items() if not k.startswith("_ansible_"))


def sent_link(call):
    """Return the shared_link request object passed to an add/update call."""
    return call.kwargs["shared_link"]


# ---- create -----------------------------------------------------------------


def test_create_file_link(files, run_module):
    files.get_shared_link_for_file.return_value = box_file()
    files.add_share_link_to_file.return_value = box_file(link())

    result = run_module(
        shared_link.main,
        {"item_type": "file", "item_id": "5", "access": "open", "can_download": True},
    )

    assert result["changed"] is True
    assert result["shared_link"]["url"] == URL
    assert result["shared_link"]["access"] == "open"
    assert result["shared_link"]["permissions"] == {
        "can_download": True,
        "can_preview": True,
        "can_edit": False,
    }
    assert result["item"] == {"id": "5", "type": "file"}
    files.get_shared_link_for_file.assert_called_once_with("5", "shared_link")
    call = files.add_share_link_to_file.call_args
    assert call.args == ("5", "shared_link")
    body = sent_link(call)
    assert body.access.value == "open"
    assert body.permissions.can_download is True
    assert body.permissions.can_preview is None  # options not given are left to Box
    files.update_shared_link_on_file.assert_not_called()


def test_create_with_no_options_uses_box_defaults(files, run_module):
    files.get_shared_link_for_file.return_value = box_file()
    files.add_share_link_to_file.return_value = box_file(link(access="company"))

    result = run_module(shared_link.main, {"item_type": "file", "item_id": "5"})

    assert result["changed"] is True
    body = sent_link(files.add_share_link_to_file.call_args)
    assert body.access is None
    assert body.permissions is None
    assert body.password is None


def test_create_with_password_expiry_and_vanity_name(files, run_module):
    files.get_shared_link_for_file.return_value = box_file()
    files.add_share_link_to_file.return_value = box_file(
        link(password=True, unshared_at="2026-12-31T00:00:00+00:00", vanity_name="dec-report"),
    )

    result = run_module(
        shared_link.main,
        {
            "item_type": "file",
            "item_id": "5",
            "password": "s3cret-Passw0rd",
            "expires_at": "2026-12-31",
            "vanity_name": "dec-report",
        },
    )

    body = sent_link(files.add_share_link_to_file.call_args)
    assert body.password == "s3cret-Passw0rd"
    assert body.unshared_at == datetime(2026, 12, 31, tzinfo=timezone.utc)
    assert body.vanity_name == "dec-report"
    assert result["shared_link"]["is_password_enabled"] is True
    assert result["shared_link"]["expires_at"] == "2026-12-31T00:00:00+00:00"
    assert result["shared_link"]["vanity_name"] == "dec-report"
    assert "warnings" not in result
    assert "s3cret-Passw0rd" not in str(visible(result))


# ---- idempotency and updates ------------------------------------------------


def test_matching_link_is_unchanged(files, run_module):
    files.get_shared_link_for_file.return_value = box_file(link())

    result = run_module(
        shared_link.main,
        {
            "item_type": "file",
            "item_id": "5",
            "access": "open",
            "can_download": True,
            "can_preview": True,
        },
    )

    assert result["changed"] is False
    assert result["shared_link"]["url"] == URL
    files.add_share_link_to_file.assert_not_called()
    files.update_shared_link_on_file.assert_not_called()


def test_link_returned_as_plain_dict_is_handled(files, run_module):
    files.get_shared_link_for_file.return_value = box_file(link(with_otp=False))
    assert isinstance(files.get_shared_link_for_file.return_value.shared_link, dict)

    result = run_module(shared_link.main, {"item_type": "file", "item_id": "5", "access": "open"})

    assert result["changed"] is False
    assert result["shared_link"]["url"] == URL


def test_update_changes_only_what_differs(files, run_module):
    files.get_shared_link_for_file.return_value = box_file(link(access="open"))
    files.update_shared_link_on_file.return_value = box_file(link(access="company"))

    result = run_module(
        shared_link.main,
        {"item_type": "file", "item_id": "5", "access": "company", "can_download": True},
    )

    assert result["changed"] is True
    assert result["shared_link"]["access"] == "company"
    call = files.update_shared_link_on_file.call_args
    assert call.args == ("5", "shared_link")
    body = sent_link(call)
    assert body.access.value == "company"
    assert body.permissions is None  # can_download already matched
    files.add_share_link_to_file.assert_not_called()


def test_update_permissions(files, run_module):
    files.get_shared_link_for_file.return_value = box_file(link(can_download=True))
    files.update_shared_link_on_file.return_value = box_file(link(can_download=False))

    result = run_module(
        shared_link.main,
        {"item_type": "file", "item_id": "5", "can_download": False},
    )

    assert result["changed"] is True
    body = sent_link(files.update_shared_link_on_file.call_args)
    # The current access and the other permissions are sent back unchanged, so an update
    # can never fall back to Box's defaults for the values the task did not mention.
    assert body.access.value == "open"
    assert body.permissions.can_download is False
    assert body.permissions.can_preview is True
    assert body.permissions.can_edit is False


def test_update_vanity_name(files, run_module):
    files.get_shared_link_for_file.return_value = box_file(link(vanity_name="old-name"))
    files.update_shared_link_on_file.return_value = box_file(link(vanity_name="new-name"))

    result = run_module(
        shared_link.main,
        {"item_type": "file", "item_id": "5", "vanity_name": "new-name"},
    )

    assert result["changed"] is True
    assert sent_link(files.update_shared_link_on_file.call_args).vanity_name == "new-name"


@pytest.mark.parametrize(
    "current, wanted",
    [
        ("2026-12-31T00:00:00+00:00", "2026-12-31"),
        ("2026-12-30T16:00:00-08:00", "2026-12-31T00:00:00Z"),
        ("2026-12-31T09:30:00+00:00", "2026-12-31T09:30:00"),
    ],
)
def test_same_expiry_in_another_format_is_unchanged(files, run_module, current, wanted):
    files.get_shared_link_for_file.return_value = box_file(link(unshared_at=current))

    result = run_module(
        shared_link.main,
        {"item_type": "file", "item_id": "5", "expires_at": wanted},
    )

    assert result["changed"] is False
    files.update_shared_link_on_file.assert_not_called()


def test_new_expiry_is_updated(files, run_module):
    files.get_shared_link_for_file.return_value = box_file(
        link(unshared_at="2026-12-31T00:00:00+00:00"),
    )
    files.update_shared_link_on_file.return_value = box_file(
        link(unshared_at="2027-01-31T00:00:00+00:00"),
    )

    result = run_module(
        shared_link.main,
        {"item_type": "file", "item_id": "5", "expires_at": "2027-01-31"},
    )

    assert result["changed"] is True
    body = sent_link(files.update_shared_link_on_file.call_args)
    assert body.unshared_at == datetime(2027, 1, 31, tzinfo=timezone.utc)


def test_invalid_expiry_fails_before_calling_box(files, run_module):
    result = run_module(
        shared_link.main,
        {"item_type": "file", "item_id": "5", "expires_at": "next tuesday"},
    )

    assert result["failed"] is True
    assert "expires_at" in result["msg"]
    files.get_shared_link_for_file.assert_not_called()


# ---- passwords --------------------------------------------------------------


def test_password_on_create_leaves_existing_password_alone(files, run_module):
    files.get_shared_link_for_file.return_value = box_file(link(password=True))

    result = run_module(
        shared_link.main,
        {"item_type": "file", "item_id": "5", "password": "s3cret-Passw0rd"},
    )

    assert result["changed"] is False
    files.update_shared_link_on_file.assert_not_called()


def test_password_on_create_adds_password_to_link_without_one(files, run_module):
    files.get_shared_link_for_file.return_value = box_file(link(password=False))
    files.update_shared_link_on_file.return_value = box_file(link(password=True))

    result = run_module(
        shared_link.main,
        {"item_type": "file", "item_id": "5", "password": "s3cret-Passw0rd"},
    )

    assert result["changed"] is True
    assert sent_link(files.update_shared_link_on_file.call_args).password == "s3cret-Passw0rd"


def test_password_always_is_resent(files, run_module):
    files.get_shared_link_for_file.return_value = box_file(link(password=True))
    files.update_shared_link_on_file.return_value = box_file(link(password=True))

    result = run_module(
        shared_link.main,
        {
            "item_type": "file",
            "item_id": "5",
            "password": "s3cret-Passw0rd",
            "update_password": "always",
        },
    )

    assert result["changed"] is True
    body = sent_link(files.update_shared_link_on_file.call_args)
    assert body.password == "s3cret-Passw0rd"
    assert body.access.value == "open"
    assert body.permissions is None


# ---- remove -----------------------------------------------------------------


def test_absent_removes_link_with_explicit_null(files, run_module):
    files.get_shared_link_for_file.return_value = box_file(link())
    files.remove_shared_link_from_file.return_value = box_file()

    result = run_module(shared_link.main, {"item_type": "file", "item_id": "5", "state": "absent"})

    assert result["changed"] is True
    assert result["shared_link"] == {}
    call = files.remove_shared_link_from_file.call_args
    assert call.args == ("5", "shared_link")
    # None would be dropped from the request body and remove nothing; Box needs a JSON null.
    assert isinstance(call.kwargs["shared_link"], NullValue)


def test_absent_without_link_is_unchanged(files, run_module):
    files.get_shared_link_for_file.return_value = box_file()

    result = run_module(shared_link.main, {"item_type": "file", "item_id": "5", "state": "absent"})

    assert result["changed"] is False
    files.remove_shared_link_from_file.assert_not_called()


def test_absent_rejects_link_options(files, run_module):
    result = run_module(
        shared_link.main,
        {"item_type": "file", "item_id": "5", "state": "absent", "access": "open"},
    )

    assert result["failed"] is True
    assert "state=present" in result["msg"]
    files.get_shared_link_for_file.assert_not_called()


# ---- check mode -------------------------------------------------------------


def test_check_mode_create_changes_nothing(files, run_module):
    files.get_shared_link_for_file.return_value = box_file()

    result = run_module(
        shared_link.main,
        {"item_type": "file", "item_id": "5", "access": "open", "_ansible_check_mode": True},
    )

    assert result["changed"] is True
    assert result["shared_link"]["url"] is None
    assert result["shared_link"]["access"] == "open"
    files.add_share_link_to_file.assert_not_called()


def test_check_mode_update_reports_new_values(files, run_module):
    files.get_shared_link_for_file.return_value = box_file(link(access="open"))

    result = run_module(
        shared_link.main,
        {
            "item_type": "file",
            "item_id": "5",
            "access": "collaborators",
            "can_download": False,
            "_ansible_check_mode": True,
        },
    )

    assert result["changed"] is True
    assert result["shared_link"]["url"] == URL
    assert result["shared_link"]["access"] == "collaborators"
    assert result["shared_link"]["permissions"]["can_download"] is False
    files.update_shared_link_on_file.assert_not_called()


def test_check_mode_remove_changes_nothing(files, run_module):
    files.get_shared_link_for_file.return_value = box_file(link())

    result = run_module(
        shared_link.main,
        {"item_type": "file", "item_id": "5", "state": "absent", "_ansible_check_mode": True},
    )

    assert result["changed"] is True
    files.remove_shared_link_from_file.assert_not_called()


# ---- folders and paths ------------------------------------------------------


def test_folder_link_by_id(folders, files, run_module):
    folders.get_shared_link_for_folder.return_value = box_folder()
    folders.add_share_link_to_folder.return_value = box_folder(link(access="collaborators"))

    result = run_module(
        shared_link.main,
        {"item_type": "folder", "item_id": "42", "access": "collaborators"},
    )

    assert result["changed"] is True
    assert result["item"] == {"id": "42", "type": "folder"}
    folders.get_shared_link_for_folder.assert_called_once_with("42", "shared_link")
    assert folders.add_share_link_to_folder.call_args.args == ("42", "shared_link")
    files.get_shared_link_for_file.assert_not_called()


def test_folder_rejects_can_edit(folders, run_module):
    result = run_module(
        shared_link.main,
        {"item_type": "folder", "item_id": "42", "can_edit": True},
    )

    assert result["failed"] is True
    assert "can_edit" in result["msg"]
    folders.get_shared_link_for_folder.assert_not_called()


def test_file_by_path(tree, files, run_module):
    reports = tree.add_folder("0", "Reports")
    tree.add_file(reports, entry("5", "q4.pdf", "file"))
    files.get_shared_link_for_file.return_value = box_file(link())

    result = run_module(
        shared_link.main,
        {"item_type": "file", "path": "/reports/Q4.PDF", "access": "open"},
    )

    assert result["changed"] is False
    assert result["item"] == {"id": "5", "type": "file"}
    files.get_shared_link_for_file.assert_called_once_with("5", "shared_link")
    assert tree.created == []  # looking an item up never creates folders


def test_folder_by_path(tree, folders, run_module):
    reports = tree.add_folder("0", "Reports")
    year = tree.add_folder(reports, "2026")
    folders.get_shared_link_for_folder.return_value = box_folder(link(), folder_id=year)

    result = run_module(shared_link.main, {"item_type": "folder", "path": "/Reports/2026"})

    assert result["item"] == {"id": year, "type": "folder"}
    folders.get_shared_link_for_folder.assert_called_once_with(year, "shared_link")


@pytest.mark.parametrize("path", ["/Reports/missing.pdf", "/Nowhere/q4.pdf"])
def test_missing_path_fails(tree, files, run_module, path):
    tree.add_folder("0", "Reports")

    result = run_module(shared_link.main, {"item_type": "file", "path": path})

    assert result["failed"] is True
    assert "does not exist" in result["msg"]
    files.get_shared_link_for_file.assert_not_called()


def test_path_names_only_a_folder_not_a_file(tree, files, run_module):
    reports = tree.add_folder("0", "Reports")
    tree.add_folder(reports, "q4.pdf")

    result = run_module(shared_link.main, {"item_type": "file", "path": "/Reports/q4.pdf"})

    assert result["failed"] is True
    assert "does not exist" in result["msg"]


# ---- arguments and errors ---------------------------------------------------


@pytest.mark.parametrize(
    "args, message",
    [
        ({"item_type": "file"}, "one of the following is required"),
        ({"item_type": "file", "item_id": "5", "path": "/a.pdf"}, "mutually exclusive"),
        ({"item_id": "5"}, "missing required arguments"),
    ],
)
def test_bad_arguments(run_module, args, message):
    result = run_module(shared_link.main, args)

    assert result["failed"] is True
    assert message in result["msg"]


def test_box_api_error_is_reported(files, run_module):
    files.get_shared_link_for_file.side_effect = api_error()

    result = run_module(shared_link.main, {"item_type": "file", "item_id": "5"})

    assert result["failed"] is True
    assert "Box API error while reading shared link" in result["msg"]
    assert result["status_code"] == 404


def test_box_rejection_of_paid_feature_is_reported(files, run_module):
    files.get_shared_link_for_file.return_value = box_file()
    files.add_share_link_to_file.side_effect = api_error(
        status=403,
        code="access_denied_insufficient_permissions",
        message="Access denied - insufficient permission",
    )

    result = run_module(
        shared_link.main,
        {"item_type": "file", "item_id": "5", "password": "s3cret-Passw0rd"},
    )

    assert result["failed"] is True
    assert "creating shared link" in result["msg"]
    assert result["status_code"] == 403
    assert "s3cret-Passw0rd" not in str(visible(result))

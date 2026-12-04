# -*- coding: utf-8 -*-
# Copyright (c) 2026 Kyle Jones
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Shared Box API helpers for the kcjones91.box collection."""

from __future__ import absolute_import, division, print_function


__metaclass__ = type

import traceback

from ansible.module_utils.basic import env_fallback, missing_required_lib


BOX_SDK_IMPORT_ERROR = None
try:
    from box_sdk_gen import (
        BoxAPIError,
        BoxCCGAuth,
        BoxClient,
        BoxDeveloperTokenAuth,
        BoxSDKError,
        CCGConfig,
        CreateFolderParent,
    )

    HAS_BOX_SDK = True
except ImportError:
    HAS_BOX_SDK = False
    BOX_SDK_IMPORT_ERROR = traceback.format_exc()
    BoxAPIError = BoxSDKError = Exception  # keeps except clauses valid without the SDK

ROOT_FOLDER_ID = "0"
PAGE_SIZE = 1000

__all__ = [
    "BOX_AUTH_MUTUALLY_EXCLUSIVE",
    "MOVE_MUTUALLY_EXCLUSIVE",
    "BoxAPIError",
    "BoxSDKError",
    "HAS_BOX_SDK",
    "ROOT_FOLDER_ID",
    "box_auth_argument_spec",
    "fail_from_box_error",
    "file_to_dict",
    "find_child_file",
    "find_child_folder",
    "find_child_item",
    "folder_to_dict",
    "get_client",
    "item_to_dict",
    "iter_folder_items",
    "move_argument_spec",
    "move_target",
    "plan_move",
    "wants_move",
    "parent_and_name",
    "resolve_folder_path",
    "split_box_path",
]


def box_auth_argument_spec():
    """Return the auth options every module in this collection accepts."""
    return dict(
        auth_method=dict(type="str", choices=["developer_token", "ccg"]),
        developer_token=dict(
            type="str",
            no_log=True,
            fallback=(env_fallback, ["BOX_DEVELOPER_TOKEN"]),
        ),
        client_id=dict(type="str", fallback=(env_fallback, ["BOX_CLIENT_ID"])),
        client_secret=dict(
            type="str",
            no_log=True,
            fallback=(env_fallback, ["BOX_CLIENT_SECRET"]),
        ),
        enterprise_id=dict(type="str", fallback=(env_fallback, ["BOX_ENTERPRISE_ID"])),
        user_id=dict(type="str", fallback=(env_fallback, ["BOX_USER_ID"])),
    )


BOX_AUTH_MUTUALLY_EXCLUSIVE = [("enterprise_id", "user_id")]


def get_client(module):
    """Build an authenticated BoxClient from module params, or fail the module."""
    if not HAS_BOX_SDK:
        module.fail_json(
            msg=missing_required_lib("box-sdk-gen"),
            exception=BOX_SDK_IMPORT_ERROR,
        )

    params = module.params
    method = params.get("auth_method")
    if method is None:
        if params.get("developer_token"):
            method = "developer_token"
        elif params.get("client_id") or params.get("client_secret"):
            method = "ccg"
        else:
            module.fail_json(
                msg="No Box credentials found. Set developer_token (or the BOX_DEVELOPER_TOKEN "
                "environment variable) for a developer token, or client_id, client_secret and "
                "enterprise_id or user_id (or the matching BOX_* environment variables) for "
                "Client Credentials Grant.",
            )

    if method == "developer_token":
        if not params.get("developer_token"):
            module.fail_json(
                msg="auth_method=developer_token requires developer_token "
                "or the BOX_DEVELOPER_TOKEN environment variable.",
            )
        auth = BoxDeveloperTokenAuth(token=params["developer_token"])
    else:
        missing = [k for k in ("client_id", "client_secret") if not params.get(k)]
        if missing:
            module.fail_json(
                msg="auth_method=ccg requires %s (or the matching BOX_* environment "
                "variables)." % ", ".join(missing),
            )
        if not (params.get("enterprise_id") or params.get("user_id")):
            module.fail_json(
                msg="auth_method=ccg requires enterprise_id or user_id.",
            )
        auth = BoxCCGAuth(
            config=CCGConfig(
                client_id=params["client_id"],
                client_secret=params["client_secret"],
                enterprise_id=params.get("enterprise_id"),
                user_id=params.get("user_id"),
            ),
        )
    return BoxClient(auth=auth)


def fail_from_box_error(module, err, action):
    """Fail the module with a readable message from a Box SDK error.

    Modules catch BoxSDKError (the SDK's base class) and pass it here.
    API errors carry an HTTP status and Box error code; other SDK errors
    (network, auth setup) only have a message.
    """
    if not isinstance(err, BoxAPIError):
        # str() of an SDK error adds a timestamp and an often-empty "Underlying error" line;
        # the message attribute holds the part a user can act on.
        detail = getattr(err, "message", None) or str(err)
        module.fail_json(msg="Box SDK error while %s: %s" % (action, detail.strip()))
    status = None
    code = None
    response = getattr(err, "response_info", None)
    if response is not None:
        status = getattr(response, "status_code", None)
        code = getattr(response, "code", None)
    msg = "Box API error while %s" % action
    if status:
        msg += " (HTTP %s%s)" % (status, ", %s" % code if code else "")
    msg += ": %s" % (getattr(err, "message", None) or str(err))
    module.fail_json(msg=msg, status_code=status, error_code=code)


def iter_folder_items(client, folder_id, fields=None):
    """Yield every item in a folder, following marker-based pagination."""
    marker = None
    while True:
        page = client.folders.get_folder_items(
            folder_id,
            fields=fields or ["type", "id", "name"],
            usemarker=True,
            marker=marker,
            limit=PAGE_SIZE,
        )
        yield from page.entries or []
        marker = page.next_marker
        if not marker:
            return


def find_child_item(client, parent_id, name, item_type, fields=None):
    """Return the item of item_type called name inside parent_id, or None.

    Box names are unique per parent without regard to case, so the
    comparison is case-insensitive to match what the API will accept.
    """
    wanted = name.casefold()
    for entry in iter_folder_items(client, parent_id, fields=fields):
        if entry.type == item_type and (entry.name or "").casefold() == wanted:
            return entry
    return None


def find_child_folder(client, parent_id, name):
    """Return the subfolder of parent_id called name, or None."""
    return find_child_item(client, parent_id, name, "folder")


def find_child_file(client, parent_id, name):
    """Return the file in parent_id called name, or None.

    Requests the sha1 and size fields so callers can compare content
    without a second API call.
    """
    return find_child_item(
        client,
        parent_id,
        name,
        "file",
        fields=["type", "id", "name", "sha1", "size"],
    )


def file_to_dict(file_obj):
    """Return a JSON-friendly summary of a Box file object."""
    data = file_obj.to_dict() if hasattr(file_obj, "to_dict") else dict(file_obj)
    parent = data.get("parent") or {}
    version = data.get("file_version") or {}
    return dict(
        id=data.get("id"),
        name=data.get("name"),
        parent_id=parent.get("id"),
        size=data.get("size"),
        sha1=data.get("sha1"),
        version_id=version.get("id"),
        modified_at=data.get("modified_at"),
    )


def folder_to_dict(folder):
    """Return a JSON-friendly summary of a Box folder object."""
    data = folder.to_dict() if hasattr(folder, "to_dict") else dict(folder)
    parent = data.get("parent") or {}
    return dict(
        id=data.get("id"),
        name=data.get("name"),
        description=data.get("description"),
        parent_id=parent.get("id"),
        created_at=data.get("created_at"),
        modified_at=data.get("modified_at"),
        item_count=(data.get("item_collection") or {}).get("total_count"),
    )


def item_to_dict(item):
    """Return a JSON-friendly summary of a folder entry (file, folder or web link)."""
    item_type = getattr(item.type, "value", item.type)
    return dict(id=item.id, name=getattr(item, "name", None), type=item_type)


def split_box_path(path):
    """Split a Box path such as ``/Reports/2026/q4.pdf`` into its names.

    Paths start at the root ``All Files`` folder; the leading slash is optional and a
    trailing slash is ignored. ``/`` is the root itself and returns an empty list.

    Raises ValueError for paths Box could never contain: empty names (``a//b``), ``.``
    or ``..``, and names with leading or trailing spaces.
    """
    stripped = path.strip("/")
    if not stripped:
        return []
    names = stripped.split("/")
    for name in names:
        if not name:
            raise ValueError("path %r contains an empty name (a double slash)." % path)
        if name in (".", ".."):
            raise ValueError(
                "path %r contains %r; relative paths are not supported." % (path, name),
            )
        if name != name.strip():
            raise ValueError(
                "path %r contains %r; Box names cannot start or end with spaces." % (path, name),
            )
    return names


def resolve_folder_path(module, client, names, create=False):
    """Walk folder names down from the root and return ``(folder_id, created)``.

    ``folder_id`` is None when a folder along the way does not exist and ``create`` is
    false, or when it would be created but the module is in check mode. ``created`` is
    true when folders were (or in check mode, would be) created.
    """
    current = ROOT_FOLDER_ID
    created = False
    for name in names:
        child = find_child_folder(client, current, name)
        if child is not None:
            current = child.id
            continue
        if not create:
            return None, created
        if module.check_mode:
            return None, True
        current = client.folders.create_folder(name, CreateFolderParent(id=current)).id
        created = True
    return current, created


def parent_and_name(module, client, create=False, default_name=None):
    """Return ``(parent_id, name, created)`` for modules that accept ``path``.

    Without ``path``, this is just ``parent_id`` and ``name`` (or ``default_name``).
    With ``path``, the last name is the item and the rest are resolved as folders, see
    resolve_folder_path(). Fails the module if the path is invalid or names only the root.
    """
    path = module.params.get("path")
    if path is None:
        return module.params["parent_id"], module.params.get("name") or default_name, False
    try:
        names = split_box_path(path)
    except ValueError as err:
        module.fail_json(msg=str(err))
    if not names:
        module.fail_json(msg="path %r names the root folder; it must end with an item name." % path)
    parent_id, created = resolve_folder_path(module, client, names[:-1], create=create)
    return parent_id, names[-1], created


def move_argument_spec():
    """Return the options that rename or move an existing folder or file."""
    return dict(
        new_name=dict(type="str"),
        new_parent_id=dict(type="str"),
        new_parent_path=dict(type="str"),
    )


MOVE_MUTUALLY_EXCLUSIVE = [("new_parent_id", "new_parent_path")]


def wants_move(module):
    """Return True when the task asks to rename or move the item."""
    params = module.params
    return any(params.get(k) is not None for k in move_argument_spec())


def move_target(module, client, source_parent_id, source_name):
    """Return ``(parent_id, name, created)`` for where a moved item should end up.

    The name defaults to the current name and the parent to the current parent, so
    ``new_name`` alone renames in place. ``new_parent_path`` is resolved like ``path``,
    creating missing folders when ``parents`` is true; see resolve_folder_path().
    """
    params = module.params
    name = params.get("new_name") or source_name
    if params.get("new_parent_path") is not None:
        try:
            names = split_box_path(params["new_parent_path"])
        except ValueError as err:
            module.fail_json(msg=str(err))
        parent_id, created = resolve_folder_path(
            module,
            client,
            names,
            create=params.get("parents", False),
        )
        return parent_id, name, created
    return params.get("new_parent_id") or source_parent_id, name, False


def plan_move(module, client, find, source_parent_id, source_name, label):
    """Decide what renaming or moving an item should do, failing when it cannot be done.

    ``find(client, parent_id, name)`` looks the item up (find_child_folder or find_child_file).
    Returns a dict with:

    - ``move``: true when the item must be renamed or moved.
    - ``source``: the item where it is now, or None if it is already gone from there.
    - ``target``: the item already at the destination, or None.
    - ``parent_id`` and ``name``: the destination. ``parent_id`` is None only in check mode,
      when the destination folders would be created first.
    - ``created``: whether destination folders were (or would be) created.

    Running the same task twice is safe: when the item is no longer at the source but is at
    the destination, nothing needs to change.
    """
    source = None
    if source_parent_id is not None:
        source = find(client, source_parent_id, source_name)
    parent_id, name, created = move_target(module, client, source_parent_id, source_name)
    plan = dict(
        move=False,
        source=source,
        target=None,
        parent_id=parent_id,
        name=name,
        created=created,
    )

    if parent_id is None:
        if not created:
            module.fail_json(
                msg="Cannot move %s: the destination folder %r does not exist. Set parents=true "
                "to create it." % (label, module.params.get("new_parent_path")),
            )
        if source is None:
            module.fail_json(msg="Cannot move %s: it does not exist." % label)
        plan["move"] = True
        return plan

    target = find(client, parent_id, name)
    plan["target"] = target
    if source is None:
        if target is None:
            module.fail_json(
                msg="Cannot move %s: it does not exist, and nothing named %r is at the "
                "destination." % (label, name),
            )
        return plan  # already moved
    if target is None:
        plan["move"] = True
    elif target.id == source.id:
        plan["move"] = source.name != name  # a rename that only changes letter case
    else:
        module.fail_json(
            msg="Cannot move %s: something named %r already exists at the destination."
            % (label, name),
        )
    return plan

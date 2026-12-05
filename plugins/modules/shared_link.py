#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2026 Okhai Omotuebe
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Ansible module that manages the shared link of a Box file or folder."""

from __future__ import absolute_import, division, print_function


__metaclass__ = type

DOCUMENTATION = r"""
module: shared_link
short_description: Create, update or remove the shared link of a Box file or folder
version_added: "0.1.0"
description:
  - Creates, updates or removes the shared link of a file or folder in Box.
  - A Box item has at most one shared link. This module makes it match the options given and
    leaves every option that is not given as it is.
  - Look the item up by O(item_id) or by its full O(path).
author:
  - Okhai Omotuebe (@okhaimie-dev)
options:
  item_type:
    description:
      - Whether the item is a file or a folder.
    type: str
    required: true
    choices: [file, folder]
  item_id:
    description:
      - ID of the file or folder.
      - Mutually exclusive with O(path). One of O(item_id) or O(path) is required.
    type: str
  path:
    description:
      - Full path of the file or folder, starting at the root C(All Files) folder, for example
        V(/Partners/AuditCo/statement.pdf). The leading slash is optional.
      - Each name along the path is matched without regard to case.
      - Mutually exclusive with O(item_id).
    type: str
  state:
    description:
      - V(present) creates the shared link if the item has none, and updates it to match the
        options given.
      - V(absent) removes the shared link if the item has one. Anyone holding the old URL loses
        access through it.
    type: str
    choices: [present, absent]
    default: present
  access:
    description:
      - Who can use the link.
      - V(open) is anyone with the link, V(company) is people in your enterprise, and
        V(collaborators) is only people already invited to the item.
      - When a link is created without this option, Box uses the enterprise's default access
        level. When a link is updated without it, the access level does not change.
      - Your Box admin may restrict which levels are allowed.
    type: str
    choices: [open, company, collaborators]
  password:
    description:
      - Password people must enter to use the link.
      - Box requires a paid account for passwords, and only allows them when O(access=open).
      - Box never returns a link's password, so the module cannot tell whether it has changed.
        See O(update_password).
    type: str
  update_password:
    description:
      - V(on_create) sets O(password) only when the link has no password, for example when the
        link is created. A task run again reports no change.
      - V(always) sends O(password) on every run, so the task always reports a change. Use it to
        change the password of an existing link.
    type: str
    choices: [on_create, always]
    default: on_create
  expires_at:
    description:
      - When the link stops working, as an ISO 8601 date or date and time, for example
        V(2026-12-31) or V(2026-12-31T17:00:00-05:00).
      - A date alone means midnight UTC at the start of that day. A time without an offset is
        read as UTC.
      - Must be in the future. Box requires a paid account for expiring links.
      - Two values that name the same moment, such as V(2026-12-31T00:00:00Z) and
        V(2026-12-30T16:00:00-08:00), are treated as equal.
    type: str
  vanity_name:
    description:
      - Custom name for the link, giving a URL such as C(https://app.box.com/v/<vanity_name>).
      - Vanity URLs can be guessed, so do not use them for confidential content.
    type: str
  can_download:
    description:
      - Whether people with the link can download the item.
      - Only applies when the link's access is V(open) or V(company).
    type: bool
  can_preview:
    description:
      - Whether people with the link can preview the item.
    type: bool
  can_edit:
    description:
      - Whether people with the link can edit the file.
      - Only valid for files.
    type: bool
extends_documentation_fragment:
  - kcjones91.box.auth
attributes:
  check_mode:
    support: full
    description: Reports what would change without calling any write APIs.
  diff_mode:
    support: none
    description: Diff output is not implemented.
notes:
  - When the module changes a link, it also sends the link's current access level, and the
    current value of every permission when any permission changes. This keeps Box from applying
    its defaults to values the task did not mention.
seealso:
  - module: kcjones91.box.file
  - module: kcjones91.box.folder
  - name: Box shared links
    description: Box documentation for shared links.
    link: https://developer.box.com/guides/shared-links/
"""

EXAMPLES = r"""
- name: Share a statement with a partner until the end of the year
  kcjones91.box.shared_link:
    item_type: file
    path: /Partners/AuditCo/2026-12/statement.pdf
    access: open
    password: "{{ vault_auditco_link_password }}"
    expires_at: "2026-12-31"
    can_download: true
  register: link

- name: Show the URL to send
  ansible.builtin.debug:
    msg: "{{ link.shared_link.url }}"

- name: Share a folder with people in the company, preview only
  kcjones91.box.shared_link:
    item_type: folder
    item_id: "123456789"
    access: company
    can_download: false

- name: Change the password of an existing link
  kcjones91.box.shared_link:
    item_type: file
    item_id: "987654321"
    password: "{{ vault_new_link_password }}"
    update_password: always

- name: Stop sharing a file
  kcjones91.box.shared_link:
    item_type: file
    path: /Partners/AuditCo/2026-12/statement.pdf
    state: absent
"""

RETURN = r"""
item:
  description: The file or folder whose link was managed.
  returned: always
  type: dict
  contains:
    id:
      description: ID of the item.
      type: str
      sample: "987654321"
    type:
      description: V(file) or V(folder).
      type: str
      sample: file
shared_link:
  description:
    - The item's shared link after the task, or an empty dict when O(state=absent).
    - In check mode, the link as it would be. A link that would be created has no
      RV(shared_link.url) yet.
  returned: always
  type: dict
  contains:
    url:
      description: URL of the link. Send this to the people you are sharing with.
      type: str
      sample: https://app.box.com/s/abc123
    download_url:
      description: Direct download URL for a file. Not set for folders.
      type: str
      sample: https://app.box.com/shared/static/abc123.pdf
    vanity_url:
      description: Vanity URL of the link, if O(vanity_name) is set.
      type: str
      sample: https://app.box.com/v/dec-statement
    vanity_name:
      description: Vanity name of the link.
      type: str
      sample: dec-statement
    access:
      description: Access level set on the link.
      type: str
      sample: open
    effective_access:
      description: Access level that applies, after enterprise and folder restrictions.
      type: str
      sample: open
    effective_permission:
      description: Permission that applies to people using the link.
      type: str
      sample: can_download
    expires_at:
      description: When the link stops working, as Box reports it, or null if it never expires.
      type: str
      sample: "2026-12-30T16:00:00-08:00"
    is_password_enabled:
      description: Whether the link requires a password.
      type: bool
      sample: true
    permissions:
      description: The permissions set on the link.
      type: dict
      sample: {"can_download": true, "can_preview": true, "can_edit": false}
    download_count:
      description: How many times the item was downloaded through the link.
      type: int
      sample: 3
    preview_count:
      description: How many times the item was previewed through the link.
      type: int
      sample: 7
"""

from datetime import datetime, timezone

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.kcjones91.box.plugins.module_utils.box_client import (
    BOX_AUTH_MUTUALLY_EXCLUSIVE,
    BoxSDKError,
    box_auth_argument_spec,
    fail_from_box_error,
    find_child_file,
    find_child_folder,
    get_client,
    parent_and_name,
)


try:
    from box_sdk_gen import (
        AddShareLinkToFileSharedLink,
        AddShareLinkToFileSharedLinkAccessField,
        AddShareLinkToFileSharedLinkPermissionsField,
        AddShareLinkToFolderSharedLink,
        AddShareLinkToFolderSharedLinkAccessField,
        AddShareLinkToFolderSharedLinkPermissionsField,
        NullValue,
        UpdateSharedLinkOnFileSharedLink,
        UpdateSharedLinkOnFileSharedLinkAccessField,
        UpdateSharedLinkOnFileSharedLinkPermissionsField,
        UpdateSharedLinkOnFolderSharedLink,
        UpdateSharedLinkOnFolderSharedLinkAccessField,
        UpdateSharedLinkOnFolderSharedLinkPermissionsField,
    )
except ImportError:
    pass  # reported by get_client()

# The API asks for these fields back from every shared link call.
FIELDS = "shared_link"

PERMISSIONS = ("can_download", "can_preview", "can_edit")

# Options that describe the link, as opposed to how to find the item.
LINK_OPTIONS = ("access", "password", "expires_at", "vanity_name") + PERMISSIONS


class LinkApi:
    """The SDK calls and request classes for one item type's shared links."""

    def __init__(self, client, item_type):
        """Pick the file or folder flavor of every call and class."""
        if item_type == "file":
            manager = client.shared_links_files
            self.get = manager.get_shared_link_for_file
            self.add = manager.add_share_link_to_file
            self.update = manager.update_shared_link_on_file
            self.remove = manager.remove_shared_link_from_file
            self.add_types = (
                AddShareLinkToFileSharedLink,
                AddShareLinkToFileSharedLinkAccessField,
                AddShareLinkToFileSharedLinkPermissionsField,
            )
            self.update_types = (
                UpdateSharedLinkOnFileSharedLink,
                UpdateSharedLinkOnFileSharedLinkAccessField,
                UpdateSharedLinkOnFileSharedLinkPermissionsField,
            )
        else:
            manager = client.shared_links_folders
            self.get = manager.get_shared_link_for_folder
            self.add = manager.add_share_link_to_folder
            self.update = manager.update_shared_link_on_folder
            self.remove = manager.remove_shared_link_from_folder
            self.add_types = (
                AddShareLinkToFolderSharedLink,
                AddShareLinkToFolderSharedLinkAccessField,
                AddShareLinkToFolderSharedLinkPermissionsField,
            )
            self.update_types = (
                UpdateSharedLinkOnFolderSharedLink,
                UpdateSharedLinkOnFolderSharedLinkAccessField,
                UpdateSharedLinkOnFolderSharedLinkPermissionsField,
            )


def parse_time(value):
    """Parse an ISO 8601 date or date and time into an aware datetime.

    A trailing Z means UTC, and a value without an offset (including a date alone) is read
    as UTC. Raises ValueError for anything else.
    """
    text = value.strip()
    if text[-1:] in ("Z", "z"):
        text = text[:-1] + "+00:00"
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def read_link(item):
    """Return the shared link of an SDK file or folder as a dict, or None if there is none.

    The SDK keeps the link as a plain dict when the response lacks a field its model
    requires, so both forms are read through to_dict().
    """
    data = item.to_dict() if hasattr(item, "to_dict") else dict(item)
    return data.get("shared_link") or None


def link_to_dict(link):
    """Return a JSON-friendly summary of a shared link dict from Box."""
    permissions = link.get("permissions") or {}
    return dict(
        url=link.get("url"),
        download_url=link.get("download_url"),
        vanity_url=link.get("vanity_url"),
        vanity_name=link.get("vanity_name"),
        access=link.get("access"),
        effective_access=link.get("effective_access"),
        effective_permission=link.get("effective_permission"),
        expires_at=link.get("unshared_at"),
        is_password_enabled=bool(link.get("is_password_enabled")),
        permissions=dict((name, permissions.get(name)) for name in PERMISSIONS),
        download_count=link.get("download_count"),
        preview_count=link.get("preview_count"),
    )


def wanted_changes(params, expires_at, current):
    """Return the link settings that differ from ``current`` (a link dict, empty if none)."""
    changes = {}
    if params["access"] is not None and params["access"] != current.get("access"):
        changes["access"] = params["access"]
    if params["vanity_name"] is not None and params["vanity_name"] != current.get("vanity_name"):
        changes["vanity_name"] = params["vanity_name"]
    if expires_at is not None:
        now = current.get("unshared_at")
        if now is None or parse_time(now) != expires_at:
            changes["unshared_at"] = expires_at
    permissions = current.get("permissions") or {}
    for name in PERMISSIONS:
        if params[name] is not None and params[name] != permissions.get(name):
            changes.setdefault("permissions", {})[name] = params[name]
    if params["password"] is not None and (
        params["update_password"] == "always" or not current.get("is_password_enabled")
    ):
        changes["password"] = params["password"]
    return changes


def build_request(types, changes, current=None):
    """Build the SDK request object for an add (current None) or update call."""
    link_type, access_type, permissions_type = types
    access = changes.get("access")
    permissions = changes.get("permissions")
    if current is not None:
        # Send back what the task did not mention, so Box keeps it instead of using defaults.
        access = access or current.get("access")
        if permissions is not None:
            merged = dict(
                (name, value)
                for name, value in (current.get("permissions") or {}).items()
                if name in PERMISSIONS and value is not None
            )
            merged.update(permissions)
            permissions = merged
    return link_type(
        access=access_type(access) if access else None,
        password=changes.get("password"),
        vanity_name=changes.get("vanity_name"),
        unshared_at=changes.get("unshared_at"),
        permissions=permissions_type(**permissions) if permissions else None,
    )


def predicted_link(current, changes):
    """Return the link dict check mode reports: the current link with the changes applied."""
    link = dict(current)
    for name in ("access", "vanity_name"):
        if name in changes:
            link[name] = changes[name]
    if "unshared_at" in changes:
        link["unshared_at"] = changes["unshared_at"].isoformat()
    if "permissions" in changes:
        link["permissions"] = dict(current.get("permissions") or {}, **changes["permissions"])
    if "password" in changes:
        link["is_password_enabled"] = True
    return link


def find_item(module, client):
    """Return the ID of the item named by item_id or path, failing if it does not exist."""
    params = module.params
    if params["item_id"] is not None:
        return params["item_id"]
    parent_id, name, dummy = parent_and_name(module, client)
    found = None
    if parent_id is not None:
        find = find_child_file if params["item_type"] == "file" else find_child_folder
        found = find(client, parent_id, name)
    if found is None:
        module.fail_json(msg="The %s %r does not exist." % (params["item_type"], params["path"]))
    return found.id


def check_arguments(module):
    """Fail on option combinations Box would reject; return expires_at parsed, or None."""
    params = module.params
    if params["state"] == "absent":
        given = [name for name in LINK_OPTIONS if params[name] is not None]
        if given:
            module.fail_json(
                msg="%s can only be set with state=present." % ", ".join(given),
            )
        return None
    if params["item_type"] == "folder" and params["can_edit"] is not None:
        module.fail_json(msg="can_edit is only valid for files; folder links cannot allow editing.")
    if params["expires_at"] is None:
        return None
    try:
        return parse_time(params["expires_at"])
    except ValueError:
        module.fail_json(
            msg="expires_at %r is not an ISO 8601 date or date and time, for example "
            "2026-12-31 or 2026-12-31T17:00:00-05:00." % params["expires_at"],
        )


def main():
    """Run the module."""
    argument_spec = box_auth_argument_spec()
    argument_spec.update(
        item_type=dict(type="str", required=True, choices=["file", "folder"]),
        item_id=dict(type="str"),
        path=dict(type="str"),
        state=dict(type="str", choices=["present", "absent"], default="present"),
        access=dict(type="str", choices=["open", "company", "collaborators"]),
        password=dict(type="str", no_log=True),
        update_password=dict(
            type="str",
            choices=["on_create", "always"],
            default="on_create",
            no_log=False,  # names a policy, not a secret
        ),
        expires_at=dict(type="str"),
        vanity_name=dict(type="str"),
        can_download=dict(type="bool"),
        can_preview=dict(type="bool"),
        can_edit=dict(type="bool"),
    )
    module = AnsibleModule(
        argument_spec=argument_spec,
        mutually_exclusive=BOX_AUTH_MUTUALLY_EXCLUSIVE + [("item_id", "path")],
        required_one_of=[("item_id", "path")],
        supports_check_mode=True,
    )
    expires_at = check_arguments(module)

    client = get_client(module)
    api = LinkApi(client, module.params["item_type"])
    action = "reading shared link"
    try:
        item_id = find_item(module, client)
        item = dict(id=item_id, type=module.params["item_type"])
        current = read_link(api.get(item_id, FIELDS))

        if module.params["state"] == "absent":
            if current is not None and not module.check_mode:
                action = "removing shared link"
                api.remove(item_id, FIELDS, shared_link=NullValue())
            module.exit_json(changed=current is not None, item=item, shared_link={})

        changes = wanted_changes(module.params, expires_at, current or {})
        if current is not None and not changes:
            module.exit_json(changed=False, item=item, shared_link=link_to_dict(current))
        if module.check_mode:
            link = predicted_link(current or {}, changes)
        elif current is None:
            action = "creating shared link"
            link = read_link(
                api.add(item_id, FIELDS, shared_link=build_request(api.add_types, changes)),
            )
        else:
            action = "updating shared link"
            request = build_request(api.update_types, changes, current)
            link = read_link(api.update(item_id, FIELDS, shared_link=request))
    except BoxSDKError as err:
        fail_from_box_error(module, err, action)

    module.exit_json(changed=True, item=item, shared_link=link_to_dict(link or {}))


if __name__ == "__main__":
    main()

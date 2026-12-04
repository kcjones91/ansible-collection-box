#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2026 Kyle Jones
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Ansible module that creates, updates and deletes Box folders."""

from __future__ import absolute_import, division, print_function


__metaclass__ = type

DOCUMENTATION = r"""
module: folder
short_description: Create, update or delete a Box folder
version_added: "0.1.0"
description:
  - Ensures a folder exists, or does not exist, in Box. Can also rename or move a folder.
  - Identify the folder either by O(name) under O(parent_id), or by its full O(path).
  - Idempotent. Folders are matched by name without regard to case, the same way Box enforces
    unique names.
author:
  - Kyle Jones (@kcjones91)
options:
  name:
    description:
      - Name of the folder.
      - Mutually exclusive with O(path). One of O(name) or O(path) is required.
    type: str
  parent_id:
    description:
      - ID of the parent folder. V(0) is the root C(All Files) folder.
      - Mutually exclusive with O(path).
    type: str
    default: "0"
  path:
    description:
      - Full path of the folder, starting at the root C(All Files) folder, for example
        V(/Reports/2026). The leading slash is optional.
      - Each name along the path is matched without regard to case.
      - Mutually exclusive with O(name) and O(parent_id).
    type: str
  parents:
    description:
      - When O(state=present), create any missing folders along O(path) or O(new_parent_path),
        like C(mkdir -p).
      - Without this, a missing folder along either path is an error.
      - Ignored when O(state=absent); a folder whose parent does not exist is already absent.
    type: bool
    default: false
  new_name:
    description:
      - Rename the folder to this name.
      - Setting O(new_name), O(new_parent_id) or O(new_parent_path) renames or moves the existing
        folder instead of creating one. If the folder is already at the destination and no
        longer at its current location, nothing changes, so the task can run repeatedly.
      - Only valid with O(state=present).
    type: str
  new_parent_id:
    description:
      - Move the folder into the folder with this ID.
      - Mutually exclusive with O(new_parent_path). See O(new_name).
    type: str
  new_parent_path:
    description:
      - Move the folder into the folder at this path, for example V(/Archive/2025).
      - Mutually exclusive with O(new_parent_id). See O(new_name).
    type: str
  description:
    description:
      - Description of the folder.
      - When set and different from the current description, the folder is updated.
    type: str
  state:
    description:
      - V(present) creates the folder if it does not exist.
      - V(absent) deletes the folder if it exists.
    type: str
    choices: [present, absent]
    default: present
  recursive:
    description:
      - When O(state=absent), delete the folder even if it is not empty.
      - Without this, deleting a non-empty folder fails.
    type: bool
    default: false
extends_documentation_fragment:
  - kcjones91.box.auth
attributes:
  check_mode:
    support: full
    description: Reports what would change without calling any write APIs.
  diff_mode:
    support: none
    description: Diff output is not implemented.
"""

EXAMPLES = r"""
- name: Ensure a Reports folder exists at the root
  kcjones91.box.folder:
    name: Reports
    description: Monthly reports
  register: reports

- name: Ensure a nested folder exists
  kcjones91.box.folder:
    name: "2026"
    parent_id: "{{ reports.folder.id }}"

- name: The same folder by path, creating any missing folders along the way
  kcjones91.box.folder:
    path: /Reports/2026
    parents: true

- name: Rename a folder in place
  kcjones91.box.folder:
    path: /Reports/Drafts
    new_name: Final

- name: Move a folder into an archive, creating the archive if needed
  kcjones91.box.folder:
    path: /Reports/2025
    new_parent_path: /Archive
    parents: true

- name: Remove a scratch folder and everything in it
  kcjones91.box.folder:
    name: scratch
    state: absent
    recursive: true

- name: Use CCG auth for every Box task in a play
  hosts: localhost
  module_defaults:
    group/kcjones91.box.box:
      client_id: "{{ box_client_id }}"
      client_secret: "{{ box_client_secret }}"
      enterprise_id: "{{ box_enterprise_id }}"
  tasks:
    - kcjones91.box.folder:
        name: Automation
"""

RETURN = r"""
folder:
  description:
    - The folder after the change, including after a rename or move.
    - When O(state=absent), the folder that was (or in check mode, would be) deleted,
      or an empty dict if it did not exist.
    - In check mode, when the folder would be created, only its name, parent and description
      are known. If its parent folders would be created too, its C(parent_id) is null.
  returned: always
  type: dict
  sample:
    id: "123456789"
    name: Reports
    description: Monthly reports
    parent_id: "0"
    created_at: "2026-12-02T18:00:00-08:00"
    modified_at: "2026-12-02T18:00:00-08:00"
    item_count: 0
"""

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.kcjones91.box.plugins.module_utils.box_client import (
    BOX_AUTH_MUTUALLY_EXCLUSIVE,
    MOVE_MUTUALLY_EXCLUSIVE,
    BoxSDKError,
    box_auth_argument_spec,
    fail_from_box_error,
    find_child_folder,
    folder_to_dict,
    get_client,
    move_argument_spec,
    parent_and_name,
    plan_move,
    wants_move,
)


try:
    from box_sdk_gen import CreateFolderParent, UpdateFolderByIdParent
except ImportError:
    pass  # reported by get_client()


def ensure_present(module, client):
    """Make the folder exist with the wanted description. Return (changed, folder dict)."""
    wanted_description = module.params["description"]
    parent_id, name, parents_created = parent_and_name(
        module,
        client,
        create=module.params["parents"],
    )
    if parent_id is None:
        if not parents_created:
            module.fail_json(
                msg="A parent folder in path %r does not exist. Set parents=true to create it."
                % module.params["path"],
            )
        # Check mode, and folders along the path would be created first.
        return True, dict(name=name, parent_id=None, description=wanted_description)

    existing = find_child_folder(client, parent_id, name)

    if existing is None:
        if module.check_mode:
            return True, dict(name=name, parent_id=parent_id, description=wanted_description)
        folder = client.folders.create_folder(name, CreateFolderParent(id=parent_id))
        if wanted_description is not None:
            folder = client.folders.update_folder_by_id(
                folder.id,
                description=wanted_description,
            )
        return True, folder_to_dict(folder)

    folder = client.folders.get_folder_by_id(existing.id)
    if wanted_description is not None and (folder.description or "") != wanted_description:
        if module.check_mode:
            result = folder_to_dict(folder)
            result["description"] = wanted_description
            return True, result
        folder = client.folders.update_folder_by_id(
            folder.id,
            description=wanted_description,
        )
        return True, folder_to_dict(folder)

    return parents_created, folder_to_dict(folder)


def ensure_moved(module, client):
    """Rename or move the folder. Return (changed, folder dict)."""
    source_parent_id, source_name, dummy = parent_and_name(module, client)
    label = "folder %r" % (module.params["path"] or source_name)
    plan = plan_move(module, client, find_child_folder, source_parent_id, source_name, label)
    wanted_description = module.params["description"]

    if not plan["move"]:
        folder = client.folders.get_folder_by_id(plan["target"].id)
        if wanted_description is not None and (folder.description or "") != wanted_description:
            if module.check_mode:
                result = folder_to_dict(folder)
                result["description"] = wanted_description
                return True, result
            folder = client.folders.update_folder_by_id(folder.id, description=wanted_description)
            return True, folder_to_dict(folder)
        return plan["created"], folder_to_dict(folder)

    source = plan["source"]
    if module.check_mode:
        result = folder_to_dict(client.folders.get_folder_by_id(source.id))
        result.update(name=plan["name"], parent_id=plan["parent_id"])
        if wanted_description is not None:
            result["description"] = wanted_description
        return True, result

    changes = dict(name=plan["name"] if source.name != plan["name"] else None)
    if plan["parent_id"] != source_parent_id:
        changes["parent"] = UpdateFolderByIdParent(id=plan["parent_id"])
    if wanted_description is not None:
        changes["description"] = wanted_description
    folder = client.folders.update_folder_by_id(source.id, **changes)
    return True, folder_to_dict(folder)


def ensure_absent(module, client):
    """Delete the folder if it exists. Return (changed, folder dict)."""
    parent_id, name, dummy = parent_and_name(module, client)
    if parent_id is None:
        return False, {}
    existing = find_child_folder(client, parent_id, name)
    if existing is None:
        return False, {}

    folder = folder_to_dict(client.folders.get_folder_by_id(existing.id))
    if not module.check_mode:
        client.folders.delete_folder_by_id(
            existing.id,
            recursive=module.params["recursive"],
        )
    return True, folder


def main():
    """Run the module."""
    argument_spec = box_auth_argument_spec()
    argument_spec.update(
        name=dict(type="str"),
        parent_id=dict(type="str", default="0"),
        path=dict(type="str"),
        parents=dict(type="bool", default=False),
        description=dict(type="str"),
        state=dict(type="str", choices=["present", "absent"], default="present"),
        recursive=dict(type="bool", default=False),
    )
    argument_spec.update(move_argument_spec())
    module = AnsibleModule(
        argument_spec=argument_spec,
        mutually_exclusive=BOX_AUTH_MUTUALLY_EXCLUSIVE
        + MOVE_MUTUALLY_EXCLUSIVE
        + [("path", "name"), ("path", "parent_id")],
        required_one_of=[("name", "path")],
        supports_check_mode=True,
    )
    moving = wants_move(module)
    if moving and module.params["state"] != "present":
        module.fail_json(msg="new_name, new_parent_id and new_parent_path require state=present.")

    client = get_client(module)
    action = "%s folder %r" % (
        "moving" if moving else "ensuring" if module.params["state"] == "present" else "removing",
        module.params["path"] or module.params["name"],
    )
    try:
        if moving:
            changed, folder = ensure_moved(module, client)
        elif module.params["state"] == "present":
            changed, folder = ensure_present(module, client)
        else:
            changed, folder = ensure_absent(module, client)
    except BoxSDKError as err:
        fail_from_box_error(module, err, action)

    module.exit_json(changed=changed, folder=folder)


if __name__ == "__main__":
    main()

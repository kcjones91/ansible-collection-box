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
  - Ensures a folder with a given name exists, or does not exist, under a parent folder in Box.
  - Idempotent. The folder is matched by name under O(parent_id), without regard to case,
    the same way Box enforces unique names.
author:
  - Kyle Jones (@kcjones91)
options:
  name:
    description:
      - Name of the folder.
    type: str
    required: true
  parent_id:
    description:
      - ID of the parent folder. V(0) is the root C(All Files) folder.
    type: str
    default: "0"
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
    - The folder after the change.
    - When O(state=absent), the folder that was (or in check mode, would be) deleted,
      or an empty dict if it did not exist.
    - In check mode, when the folder would be created, only O(name) and O(parent_id) are known.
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
    BoxSDKError,
    box_auth_argument_spec,
    fail_from_box_error,
    find_child_folder,
    folder_to_dict,
    get_client,
)


try:
    from box_sdk_gen import CreateFolderParent
except ImportError:
    pass  # reported by get_client()


def ensure_present(module, client):
    """Make the folder exist with the wanted description. Return (changed, folder dict)."""
    name = module.params["name"]
    parent_id = module.params["parent_id"]
    wanted_description = module.params["description"]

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

    return False, folder_to_dict(folder)


def ensure_absent(module, client):
    """Delete the folder if it exists. Return (changed, folder dict)."""
    existing = find_child_folder(
        client,
        module.params["parent_id"],
        module.params["name"],
    )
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
        name=dict(type="str", required=True),
        parent_id=dict(type="str", default="0"),
        description=dict(type="str"),
        state=dict(type="str", choices=["present", "absent"], default="present"),
        recursive=dict(type="bool", default=False),
    )
    module = AnsibleModule(
        argument_spec=argument_spec,
        mutually_exclusive=BOX_AUTH_MUTUALLY_EXCLUSIVE,
        supports_check_mode=True,
    )

    client = get_client(module)
    action = "%s folder %r" % (
        "ensuring" if module.params["state"] == "present" else "removing",
        module.params["name"],
    )
    try:
        if module.params["state"] == "present":
            changed, folder = ensure_present(module, client)
        else:
            changed, folder = ensure_absent(module, client)
    except BoxSDKError as err:
        fail_from_box_error(module, err, action)

    module.exit_json(changed=changed, folder=folder)


if __name__ == "__main__":
    main()

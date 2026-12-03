#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2026 Kyle Jones
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Ansible module that reads a Box folder and its contents."""

from __future__ import absolute_import, division, print_function


__metaclass__ = type

DOCUMENTATION = r"""
module: folder_info
short_description: Get details and contents of a Box folder
version_added: "0.1.0"
description:
  - Returns a Box folder's details and the items it contains.
  - Look the folder up either by O(folder_id), or by O(name) under O(parent_id).
author:
  - Kyle Jones (@kcjones91)
options:
  folder_id:
    description:
      - ID of the folder. V(0) is the root C(All Files) folder.
      - Mutually exclusive with O(name).
    type: str
  name:
    description:
      - Name of the folder to find under O(parent_id), matched without regard to case.
      - Mutually exclusive with O(folder_id).
    type: str
  parent_id:
    description:
      - ID of the folder to search in when using O(name).
    type: str
    default: "0"
  list_items:
    description:
      - Whether to return the folder's items in RV(contents).
      - Large folders are paged through in full.
    type: bool
    default: true
extends_documentation_fragment:
  - kcjones91.box.auth
attributes:
  check_mode:
    support: full
    description: This module only reads data.
  diff_mode:
    support: N/A
    description: This module only reads data.
"""

EXAMPLES = r"""
- name: List everything in the root folder
  kcjones91.box.folder_info:
  register: root

- name: Show item names
  ansible.builtin.debug:
    msg: "{{ root.contents | map(attribute='name') | list }}"

- name: Look up a folder by name
  kcjones91.box.folder_info:
    name: Reports
    list_items: false
  register: reports

- name: Look up a folder by ID
  kcjones91.box.folder_info:
    folder_id: "123456789"
"""

RETURN = r"""
exists:
  description: Whether the folder was found. Only false when looking up by O(name).
  returned: always
  type: bool
  sample: true
folder:
  description: The folder's details, or an empty dict if it was not found.
  returned: always
  type: dict
  sample:
    id: "123456789"
    name: Reports
    description: Monthly reports
    parent_id: "0"
    created_at: "2026-12-02T18:00:00-08:00"
    modified_at: "2026-12-02T18:00:00-08:00"
    item_count: 2
contents:
  description:
    - Items in the folder (files, subfolders and web links).
    - Empty when O(list_items=false) or the folder was not found.
  returned: always
  type: list
  elements: dict
  sample:
    - id: "222"
      name: q4.pdf
      type: file
    - id: "333"
      name: drafts
      type: folder
"""

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.kcjones91.box.plugins.module_utils.box_client import (
    BOX_AUTH_MUTUALLY_EXCLUSIVE,
    ROOT_FOLDER_ID,
    BoxSDKError,
    box_auth_argument_spec,
    fail_from_box_error,
    find_child_folder,
    folder_to_dict,
    get_client,
    item_to_dict,
    iter_folder_items,
)


def main():
    """Run the module."""
    argument_spec = box_auth_argument_spec()
    argument_spec.update(
        folder_id=dict(type="str"),
        name=dict(type="str"),
        parent_id=dict(type="str", default="0"),
        list_items=dict(type="bool", default=True),
    )
    module = AnsibleModule(
        argument_spec=argument_spec,
        mutually_exclusive=BOX_AUTH_MUTUALLY_EXCLUSIVE + [("folder_id", "name")],
        supports_check_mode=True,
    )

    client = get_client(module)
    params = module.params
    try:
        folder_id = params["folder_id"]
        if params["name"]:
            match = find_child_folder(client, params["parent_id"], params["name"])
            if match is None:
                module.exit_json(changed=False, exists=False, folder={}, contents=[])
            folder_id = match.id
        folder_id = folder_id or ROOT_FOLDER_ID

        folder = folder_to_dict(client.folders.get_folder_by_id(folder_id))
        contents = []
        if params["list_items"]:
            contents = [item_to_dict(i) for i in iter_folder_items(client, folder_id)]
    except BoxSDKError as err:
        fail_from_box_error(module, err, "reading folder")

    module.exit_json(changed=False, exists=True, folder=folder, contents=contents)


if __name__ == "__main__":
    main()

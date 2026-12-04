#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2026 Kyle Jones
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Ansible module that reads the details of a file in Box."""

from __future__ import absolute_import, division, print_function


__metaclass__ = type

DOCUMENTATION = r"""
module: file_info
short_description: Get details of a file in Box
version_added: "0.1.0"
description:
  - Returns a Box file's details, including its size, SHA-1 and current version.
  - Look the file up by O(file_id), by O(name) under O(parent_id), or by its full O(path).
author:
  - Kyle Jones (@kcjones91)
options:
  file_id:
    description:
      - ID of the file.
      - Mutually exclusive with O(name) and O(path). One of O(file_id), O(name) or O(path) is
        required.
    type: str
  name:
    description:
      - Name of the file to find under O(parent_id), matched without regard to case.
      - Mutually exclusive with O(file_id) and O(path).
    type: str
  parent_id:
    description:
      - ID of the folder to search in when using O(name). V(0) is the root C(All Files) folder.
      - Mutually exclusive with O(path).
    type: str
    default: "0"
  path:
    description:
      - Full path of the file, starting at the root C(All Files) folder, for example
        V(/Reports/2026/q4.pdf). The leading slash is optional.
      - Each name along the path is matched without regard to case.
      - Mutually exclusive with O(file_id), O(name) and O(parent_id).
    type: str
extends_documentation_fragment:
  - kcjones91.box.auth
attributes:
  check_mode:
    support: full
    description: This module only reads data.
  diff_mode:
    support: N/A
    description: This module only reads data.
seealso:
  - module: kcjones91.box.file
  - module: kcjones91.box.folder_info
"""

EXAMPLES = r"""
- name: Look up a file by name
  kcjones91.box.file_info:
    name: q4.pdf
    parent_id: "123456789"
  register: report

- name: Show its SHA-1
  ansible.builtin.debug:
    msg: "{{ report.file.sha1 }}"
  when: report.exists

- name: Look up a file by path
  kcjones91.box.file_info:
    path: /Reports/2026/q4.pdf

- name: Look up a file by ID
  kcjones91.box.file_info:
    file_id: "987654321"

- name: Fail early if a required file is missing
  kcjones91.box.file_info:
    name: config.json
    parent_id: "123456789"
  register: config
  failed_when: not config.exists

- name: Check whether a local file matches the copy in Box
  ansible.builtin.stat:
    path: /srv/reports/q4.pdf
    checksum_algorithm: sha1
  register: local_report

- name: Report whether an upload is needed
  ansible.builtin.debug:
    msg: "{{ 'up to date' if report.file.sha1 == local_report.stat.checksum else 'needs upload' }}"
  when: report.exists
"""

RETURN = r"""
exists:
  description:
    - Whether the file was found.
    - Only false when looking up by O(name) or O(path). A missing O(file_id) fails with the Box
      API error.
  returned: always
  type: bool
  sample: true
file:
  description: The file's details, or an empty dict if it was not found.
  returned: always
  type: dict
  contains:
    id:
      description: ID of the file.
      type: str
      sample: "987654321"
    name:
      description: Name of the file.
      type: str
      sample: q4.pdf
    parent_id:
      description: ID of the folder that holds the file.
      type: str
      sample: "123456789"
    size:
      description: Size of the file in bytes.
      type: int
      sample: 482133
    sha1:
      description: SHA-1 of the file's current version, as calculated by Box.
      type: str
      sample: 85136c79cbf9fe36bb9d05d0639c70c265c18d37
    version_id:
      description: ID of the file's current version.
      type: str
      sample: "1122334455"
    modified_at:
      description: When the file was last modified.
      type: str
      sample: "2026-12-02T18:00:00-08:00"
"""

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.kcjones91.box.plugins.module_utils.box_client import (
    BOX_AUTH_MUTUALLY_EXCLUSIVE,
    BoxSDKError,
    box_auth_argument_spec,
    fail_from_box_error,
    file_to_dict,
    find_child_file,
    get_client,
    parent_and_name,
)


def main():
    """Run the module."""
    argument_spec = box_auth_argument_spec()
    argument_spec.update(
        file_id=dict(type="str"),
        name=dict(type="str"),
        parent_id=dict(type="str", default="0"),
        path=dict(type="str"),
    )
    module = AnsibleModule(
        argument_spec=argument_spec,
        mutually_exclusive=BOX_AUTH_MUTUALLY_EXCLUSIVE
        + [("file_id", "name", "path"), ("path", "parent_id")],
        required_one_of=[("file_id", "name", "path")],
        supports_check_mode=True,
    )

    client = get_client(module)
    params = module.params
    try:
        file_id = params["file_id"]
        if file_id is None:
            parent_id, name, dummy = parent_and_name(module, client)
            match = find_child_file(client, parent_id, name) if parent_id is not None else None
            if match is None:
                module.exit_json(changed=False, exists=False, file={})
            file_id = match.id
        file_info = file_to_dict(client.files.get_file_by_id(file_id))
    except BoxSDKError as err:
        fail_from_box_error(module, err, "reading file")

    module.exit_json(changed=False, exists=True, file=file_info)


if __name__ == "__main__":
    main()

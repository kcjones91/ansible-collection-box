#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2026 Kyle Jones
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Ansible module that uploads, versions and deletes files in Box."""

from __future__ import absolute_import, division, print_function


__metaclass__ = type

DOCUMENTATION = r"""
module: file
short_description: Upload, update or delete a file in Box
version_added: "0.1.0"
description:
  - Ensures a local file is present in a Box folder with the same content, or that a file is absent.
  - Idempotent. The SHA-1 of the local file is compared with the SHA-1 Box stores, so an unchanged
    file is never uploaded again.
  - When the content differs, a new version of the existing Box file is uploaded, which keeps the
    file's ID, shared links and version history.
  - Files are matched by name under O(parent_id), without regard to case, the same way Box enforces
    unique names.
author:
  - Kyle Jones (@kcjones91)
options:
  src:
    description:
      - Path to the local file to upload, on the host where the module runs.
      - Required when O(state=present).
    type: path
  name:
    description:
      - Name of the file in Box.
      - Defaults to the file name of O(src).
      - Required when O(state=absent).
    type: str
  parent_id:
    description:
      - ID of the Box folder that holds the file. V(0) is the root C(All Files) folder.
    type: str
    default: "0"
  state:
    description:
      - V(present) uploads the file if it is missing, or uploads a new version if its content
        differs.
      - V(absent) deletes the file if it exists. Box moves deleted files to the trash, where they
        can be restored until the trash is purged.
    type: str
    choices: [present, absent]
    default: present
extends_documentation_fragment:
  - kcjones91.box.auth
attributes:
  check_mode:
    support: full
    description: Reports what would change without uploading or deleting anything.
  diff_mode:
    support: none
    description: Diff output is not implemented.
seealso:
  - module: kcjones91.box.file_info
notes:
  - New files larger than 50 MB are sent with Box's chunked upload API.
  - Uploading a new version of an existing file larger than 50 MB is not supported yet, and fails
    with an error instead of changing anything.
"""

EXAMPLES = r"""
- name: Upload a report to a Box folder
  kcjones91.box.file:
    src: /srv/reports/q4.pdf
    parent_id: "123456789"
  register: upload

- name: Upload under a different name
  kcjones91.box.file:
    src: /srv/reports/latest.pdf
    name: q4-final.pdf
    parent_id: "123456789"

- name: Upload every report in a directory
  kcjones91.box.file:
    src: "{{ item }}"
    parent_id: "123456789"
  loop: "{{ query('ansible.builtin.fileglob', '/srv/reports/*.pdf') }}"

- name: Delete a file
  kcjones91.box.file:
    name: q3-draft.pdf
    parent_id: "123456789"
    state: absent
"""

RETURN = r"""
file:
  description:
    - The file after the change.
    - When O(state=absent), the file that was (or in check mode, would be) deleted, or an empty
      dict if it did not exist.
    - In check mode, when the file would be uploaded, only the local name, size and SHA-1 are known.
  returned: always
  type: dict
  sample:
    id: "987654321"
    name: q4.pdf
    parent_id: "123456789"
    size: 482133
    sha1: 85136c79cbf9fe36bb9d05d0639c70c265c18d37
    version_id: "1122334455"
    modified_at: "2026-12-02T18:00:00-08:00"
action:
  description: What the module did, or in check mode would do.
  returned: always
  type: str
  choices: [uploaded, new_version, deleted, none]
  sample: new_version
"""

import os

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.kcjones91.box.plugins.module_utils.box_client import (
    BOX_AUTH_MUTUALLY_EXCLUSIVE,
    BoxSDKError,
    box_auth_argument_spec,
    fail_from_box_error,
    file_to_dict,
    find_child_file,
    get_client,
)


try:
    from box_sdk_gen import (
        UploadFileAttributes,
        UploadFileAttributesParentField,
        UploadFileVersionAttributes,
    )
except ImportError:
    pass  # reported by get_client()

# Box's limit for a single-request upload. Larger files must use chunked upload.
SIMPLE_UPLOAD_LIMIT = 50 * 1024 * 1024


def local_file_summary(module, src, name):
    """Return the local file's name, size and SHA-1, failing if it is unreadable."""
    if not os.path.isfile(src):
        module.fail_json(msg="src %s does not exist or is not a regular file." % src)
    if not os.access(src, os.R_OK):
        module.fail_json(msg="src %s is not readable." % src)
    return dict(
        name=name,
        size=os.path.getsize(src),
        sha1=module.digest_from_file(src, "sha1"),
    )


def upload_new(client, src, local, parent_id):
    """Upload src as a new file and return the Box file object."""
    if local["size"] > SIMPLE_UPLOAD_LIMIT:
        with open(src, "rb") as stream:
            return client.chunked_uploads.upload_big_file(
                stream,
                local["name"],
                local["size"],
                parent_id,
            )
    attributes = UploadFileAttributes(
        name=local["name"],
        parent=UploadFileAttributesParentField(id=parent_id),
    )
    with open(src, "rb") as stream:
        return client.uploads.upload_file(attributes, stream).entries[0]


def upload_version(module, client, src, local, file_id):
    """Upload src as a new version of file_id and return the Box file object."""
    if local["size"] > SIMPLE_UPLOAD_LIMIT:
        module.fail_json(
            msg="%s is larger than 50 MB and differs from the copy in Box. Uploading new "
            "versions of files this large is not supported yet; nothing was changed." % src,
        )
    attributes = UploadFileVersionAttributes(name=local["name"])
    with open(src, "rb") as stream:
        return client.uploads.upload_file_version(file_id, attributes, stream).entries[0]


def ensure_present(module, client):
    """Make the Box file match src. Return (changed, action, file dict)."""
    src = module.params["src"]
    parent_id = module.params["parent_id"]
    local = local_file_summary(module, src, module.params["name"] or os.path.basename(src))

    existing = find_child_file(client, parent_id, local["name"])

    if existing is None:
        if module.check_mode:
            return True, "uploaded", dict(local, parent_id=parent_id)
        return True, "uploaded", file_to_dict(upload_new(client, src, local, parent_id))

    if (existing.sha_1 or "").lower() == local["sha1"]:
        return False, "none", file_to_dict(client.files.get_file_by_id(existing.id))

    if module.check_mode:
        result = file_to_dict(client.files.get_file_by_id(existing.id))
        result.update(size=local["size"], sha1=local["sha1"])
        return True, "new_version", result
    return (
        True,
        "new_version",
        file_to_dict(
            upload_version(module, client, src, local, existing.id),
        ),
    )


def ensure_absent(module, client):
    """Delete the named file if it exists. Return (changed, action, file dict)."""
    existing = find_child_file(client, module.params["parent_id"], module.params["name"])
    if existing is None:
        return False, "none", {}

    result = file_to_dict(client.files.get_file_by_id(existing.id))
    if not module.check_mode:
        client.files.delete_file_by_id(existing.id)
    return True, "deleted", result


def main():
    """Run the module."""
    argument_spec = box_auth_argument_spec()
    argument_spec.update(
        src=dict(type="path"),
        name=dict(type="str"),
        parent_id=dict(type="str", default="0"),
        state=dict(type="str", choices=["present", "absent"], default="present"),
    )
    module = AnsibleModule(
        argument_spec=argument_spec,
        mutually_exclusive=BOX_AUTH_MUTUALLY_EXCLUSIVE,
        required_if=[("state", "present", ["src"]), ("state", "absent", ["name"])],
        supports_check_mode=True,
    )

    client = get_client(module)
    present = module.params["state"] == "present"
    target = module.params["name"] or module.params["src"]
    try:
        if present:
            changed, action, file_info = ensure_present(module, client)
        else:
            changed, action, file_info = ensure_absent(module, client)
    except BoxSDKError as err:
        fail_from_box_error(
            module,
            err,
            "%s file %r" % ("uploading" if present else "deleting", target),
        )

    module.exit_json(changed=changed, action=action, file=file_info)


if __name__ == "__main__":
    main()

#!/usr/bin/python
# -*- coding: utf-8 -*-
# Copyright (c) 2026 Kyle Jones
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Ansible module that uploads, versions and deletes files in Box."""

from __future__ import absolute_import, division, print_function


__metaclass__ = type

DOCUMENTATION = r"""
module: file
short_description: Upload, update, rename, move or delete a file in Box
version_added: "0.1.0"
description:
  - Ensures a local file is present in a Box folder with the same content, or that a file is absent.
  - Idempotent. The SHA-1 of the local file is compared with the SHA-1 Box stores, so an unchanged
    file is never uploaded again.
  - When the content differs, a new version of the existing Box file is uploaded, which keeps the
    file's ID, shared links and version history.
  - Identify the file either by O(name) under O(parent_id), or by its full O(path).
  - Files are matched by name without regard to case, the same way Box enforces unique names.
author:
  - Kyle Jones (@kcjones91)
options:
  src:
    description:
      - Path to the local file to upload, on the host where the module runs.
      - Required when O(state=present), unless renaming or moving with O(new_name),
        O(new_parent_id) or O(new_parent_path).
      - Mutually exclusive with O(new_name), O(new_parent_id) and O(new_parent_path).
    type: path
  name:
    description:
      - Name of the file in Box.
      - Defaults to the file name of O(src).
      - Mutually exclusive with O(path).
      - When O(state=absent), one of O(name) or O(path) is required.
    type: str
  parent_id:
    description:
      - ID of the Box folder that holds the file. V(0) is the root C(All Files) folder.
      - Mutually exclusive with O(path).
    type: str
    default: "0"
  path:
    description:
      - Full path of the file in Box, starting at the root C(All Files) folder, for example
        V(/Reports/2026/q4.pdf). The leading slash is optional.
      - The last name in the path is the file name, so it can differ from the name of O(src).
      - Each name along the path is matched without regard to case.
      - Mutually exclusive with O(name) and O(parent_id).
    type: str
  parents:
    description:
      - When O(state=present), create any missing folders along O(path) or O(new_parent_path),
        like C(mkdir -p).
      - Without this, a missing folder along either path is an error.
      - Ignored when O(state=absent).
    type: bool
    default: false
  new_name:
    description:
      - Rename the file to this name.
      - Setting O(new_name), O(new_parent_id) or O(new_parent_path) renames or moves the existing
        Box file instead of uploading. If the file is already at the destination and no longer at
        its current location, nothing changes, so the task can run repeatedly.
      - Only valid with O(state=present).
    type: str
  new_parent_id:
    description:
      - Move the file into the folder with this ID.
      - Mutually exclusive with O(new_parent_path). See O(new_name).
    type: str
  new_parent_path:
    description:
      - Move the file into the folder at this path, for example V(/Archive/2025).
      - Mutually exclusive with O(new_parent_id). See O(new_name).
    type: str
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

- name: Upload to a path, creating the folders along the way
  kcjones91.box.file:
    src: /srv/reports/q4.pdf
    path: /Reports/2026/q4.pdf
    parents: true

- name: Upload every report in a directory
  kcjones91.box.file:
    src: "{{ item }}"
    parent_id: "123456789"
  loop: "{{ query('ansible.builtin.fileglob', '/srv/reports/*.pdf') }}"

- name: Rename a file
  kcjones91.box.file:
    path: /Reports/2026/draft.pdf
    new_name: q4-final.pdf

- name: Move a file into an archive folder
  kcjones91.box.file:
    path: /Reports/2026/q3.pdf
    new_parent_path: /Archive/2026
    parents: true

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
      If its parent folders would be created too, its C(parent_id) is null.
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
  choices: [uploaded, new_version, moved, deleted, none]
  sample: new_version
"""

import os

from ansible.module_utils.basic import AnsibleModule

from ansible_collections.kcjones91.box.plugins.module_utils.box_client import (
    BOX_AUTH_MUTUALLY_EXCLUSIVE,
    MOVE_MUTUALLY_EXCLUSIVE,
    BoxSDKError,
    box_auth_argument_spec,
    fail_from_box_error,
    file_to_dict,
    find_child_file,
    get_client,
    move_argument_spec,
    parent_and_name,
    plan_move,
    wants_move,
)


try:
    from box_sdk_gen import (
        UpdateFileByIdParent,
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
    # Check the local file before touching Box, so a bad src never leaves new folders behind.
    local = local_file_summary(module, src, None)
    parent_id, local["name"], parents_created = parent_and_name(
        module,
        client,
        create=module.params["parents"],
        default_name=os.path.basename(src),
    )
    if parent_id is None:
        if not parents_created:
            module.fail_json(
                msg="A parent folder in path %r does not exist. Set parents=true to create it."
                % module.params["path"],
            )
        # Check mode, and folders along the path would be created first.
        return True, "uploaded", dict(local, parent_id=None)

    existing = find_child_file(client, parent_id, local["name"])

    if existing is None:
        if module.check_mode:
            return True, "uploaded", dict(local, parent_id=parent_id)
        return True, "uploaded", file_to_dict(upload_new(client, src, local, parent_id))

    if (existing.sha_1 or "").lower() == local["sha1"]:
        return parents_created, "none", file_to_dict(client.files.get_file_by_id(existing.id))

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


def ensure_moved(module, client):
    """Rename or move the Box file. Return (changed, action, file dict)."""
    source_parent_id, source_name, dummy = parent_and_name(module, client)
    label = "file %r" % (module.params["path"] or source_name)
    plan = plan_move(module, client, find_child_file, source_parent_id, source_name, label)

    if not plan["move"]:
        result = file_to_dict(client.files.get_file_by_id(plan["target"].id))
        return plan["created"], "none", result

    source = plan["source"]
    if module.check_mode:
        result = file_to_dict(client.files.get_file_by_id(source.id))
        result.update(name=plan["name"], parent_id=plan["parent_id"])
        return True, "moved", result

    changes = dict(name=plan["name"] if source.name != plan["name"] else None)
    if plan["parent_id"] != source_parent_id:
        changes["parent"] = UpdateFileByIdParent(id=plan["parent_id"])
    return True, "moved", file_to_dict(client.files.update_file_by_id(source.id, **changes))


def ensure_absent(module, client):
    """Delete the named file if it exists. Return (changed, action, file dict)."""
    parent_id, name, dummy = parent_and_name(module, client)
    existing = find_child_file(client, parent_id, name) if parent_id is not None else None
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
        path=dict(type="str"),
        parents=dict(type="bool", default=False),
        state=dict(type="str", choices=["present", "absent"], default="present"),
    )
    argument_spec.update(move_argument_spec())
    module = AnsibleModule(
        argument_spec=argument_spec,
        mutually_exclusive=BOX_AUTH_MUTUALLY_EXCLUSIVE
        + MOVE_MUTUALLY_EXCLUSIVE
        + [
            ("path", "name"),
            ("path", "parent_id"),
            ("src", "new_name"),
            ("src", "new_parent_id"),
            ("src", "new_parent_path"),
        ],
        required_if=[("state", "absent", ["name", "path"], True)],
        supports_check_mode=True,
    )
    moving = wants_move(module)
    present = module.params["state"] == "present"
    if moving and not present:
        module.fail_json(msg="new_name, new_parent_id and new_parent_path require state=present.")
    if moving and not (module.params["name"] or module.params["path"]):
        module.fail_json(msg="Renaming or moving needs the file's current name or path.")
    if present and not moving and not module.params["src"]:
        module.fail_json(
            msg="state is present but src is missing. Set src to upload, or new_name, "
            "new_parent_id or new_parent_path to rename or move.",
        )

    client = get_client(module)
    target = module.params["path"] or module.params["name"] or module.params["src"]
    verb = "moving" if moving else "uploading" if present else "deleting"
    try:
        if moving:
            changed, action, file_info = ensure_moved(module, client)
        elif present:
            changed, action, file_info = ensure_present(module, client)
        else:
            changed, action, file_info = ensure_absent(module, client)
    except BoxSDKError as err:
        fail_from_box_error(module, err, "%s file %r" % (verb, target))

    module.exit_json(changed=changed, action=action, file=file_info)


if __name__ == "__main__":
    main()

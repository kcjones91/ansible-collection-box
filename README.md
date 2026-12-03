# kcjones91.box

[![CI](https://github.com/kcjones91/ansible-collection-box/actions/workflows/tests.yml/badge.svg)](https://github.com/kcjones91/ansible-collection-box/actions/workflows/tests.yml)

An Ansible collection for managing [Box](https://www.box.com) content, built on Box's official
Python SDK ([`box-sdk-gen`](https://github.com/box/box-python-sdk-gen)).

Every module is idempotent (files are compared by SHA-1, so unchanged files are never re-uploaded), supports check mode, and shares one authentication model, so a play
can configure credentials once with `module_defaults`.

## Included content

<!--start collection content-->
### Modules
Name | Description
--- | ---
[kcjones91.box.file](https://github.com/kcjones91/ansible-collection-box/blob/main/docs/kcjones91.box.file_module.rst)|Upload, update or delete a file in Box
[kcjones91.box.folder](https://github.com/kcjones91/ansible-collection-box/blob/main/docs/kcjones91.box.folder_module.rst)|Create, update or delete a Box folder
[kcjones91.box.folder_info](https://github.com/kcjones91/ansible-collection-box/blob/main/docs/kcjones91.box.folder_info_module.rst)|Get details and contents of a Box folder

<!--end collection content-->

## Requirements

<!--start requires_ansible-->
## Ansible version compatibility

This collection has been tested against following Ansible versions: **>=2.16.0**.

For collections that support Ansible 2.9, please ensure you update your `network_os` to use the
fully qualified collection name (for example, `cisco.ios.ios`).
Plugins and modules within a collection may be tested with only specific Ansible versions.
A collection may contain metadata that identifies these versions.
PEP440 is the schema used to describe the versions of Ansible.
<!--end requires_ansible-->

- Python package `box-sdk-gen` on the host that runs the modules (usually `localhost`):

  ```bash
  pip install box-sdk-gen
  ```

## Installation

```bash
ansible-galaxy collection install git+https://github.com/kcjones91/ansible-collection-box.git
```

## Authentication

| Method | When to use it | Options / environment variables |
| --- | --- | --- |
| Developer token | Quick local testing. Tokens expire after 60 minutes. | `developer_token` / `BOX_DEVELOPER_TOKEN` |
| Client Credentials Grant (CCG) | Automation and CI | `client_id`, `client_secret`, plus `enterprise_id` or `user_id` / `BOX_CLIENT_ID`, `BOX_CLIENT_SECRET`, `BOX_ENTERPRISE_ID`, `BOX_USER_ID` |

Secrets are marked `no_log` and never appear in task output. Keep them in Ansible Vault or
environment variables, never in playbooks.

## Example

```yaml
- name: Organize Box reports
  hosts: localhost
  gather_facts: false
  module_defaults:
    group/kcjones91.box.box:
      client_id: "{{ box_client_id }}"
      client_secret: "{{ box_client_secret }}"
      enterprise_id: "{{ box_enterprise_id }}"
  tasks:
    - name: Ensure the Reports folder exists
      kcjones91.box.folder:
        name: Reports
        description: Monthly reports
      register: reports

    - name: Ensure a folder for this year inside it
      kcjones91.box.folder:
        name: "2026"
        parent_id: "{{ reports.folder.id }}"

    - name: List what's in Reports
      kcjones91.box.folder_info:
        folder_id: "{{ reports.folder.id }}"
      register: listing

    - name: Show item names
      ansible.builtin.debug:
        msg: "{{ listing.contents | map(attribute='name') | list }}"
```

## Development

The repo includes a dev container with every tool preinstalled. In VS Code, install the
Dev Containers extension and choose **Reopen in Container**.

Without the container, check the collection out under an `ansible_collections/<namespace>/<name>`
path, which `ansible-test` requires:

```bash
mkdir -p ~/src/ansible_collections/kcjones91
git clone https://github.com/kcjones91/ansible-collection-box.git ~/src/ansible_collections/kcjones91/box
cd ~/src/ansible_collections/kcjones91/box
pip install ansible-core box-sdk-gen pytest pytest-xdist

ansible-test sanity --python 3.13 --requirements    # docs, lint, import checks
ansible-test units --python 3.13 --requirements     # mocked-SDK unit tests
```

## Roadmap

- `file_info` module
- Integration tests against a Box developer account using CCG in CI
- Publish to Ansible Galaxy

## License

GNU General Public License v3.0 or later. See [LICENSE](LICENSE).

.. _kcjones91.box.file_module:


******************
kcjones91.box.file
******************

**Upload, update, rename, move or delete a file in Box**


Version added: 0.1.0

.. contents::
   :local:
   :depth: 1


Synopsis
--------
- Ensures a local file is present in a Box folder with the same content, or that a file is absent.
- Idempotent. The SHA-1 of the local file is compared with the SHA-1 Box stores, so an unchanged file is never uploaded again.
- When the content differs, a new version of the existing Box file is uploaded, which keeps the file's ID, shared links and version history.
- Identify the file either by O(name) under O(parent_id), or by its full O(path).
- Files are matched by name without regard to case, the same way Box enforces unique names.



Requirements
------------
The below requirements are needed on the host that executes this module.

- box-sdk-gen >= 1.0.0


Parameters
----------

.. raw:: html

    <table  border=0 cellpadding=0 class="documentation-table">
        <tr>
            <th colspan="1">Parameter</th>
            <th>Choices/<font color="blue">Defaults</font></th>
            <th width="100%">Comments</th>
        </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>auth_method</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                        <ul style="margin: 0; padding: 0"><b>Choices:</b>
                                    <li>developer_token</li>
                                    <li>ccg</li>
                        </ul>
                </td>
                <td>
                        <div>How to authenticate to the Box API.</div>
                        <div>V(developer_token) uses a short-lived developer token from the Box developer console. Good for quick local testing; tokens expire after 60 minutes.</div>
                        <div>V(ccg) uses Client Credentials Grant with a Box server app. Use this for automation and CI.</div>
                        <div>When omitted, V(developer_token) is used if O(developer_token) is set, otherwise V(ccg).</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>client_id</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Client ID of the Box app, for O(auth_method=ccg).</div>
                        <div>If not set, the value of the E(BOX_CLIENT_ID) environment variable is used.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>client_secret</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Client secret of the Box app, for O(auth_method=ccg).</div>
                        <div>If not set, the value of the E(BOX_CLIENT_SECRET) environment variable is used.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>developer_token</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Box developer token.</div>
                        <div>If not set, the value of the E(BOX_DEVELOPER_TOKEN) environment variable is used.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>enterprise_id</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Enterprise ID to authenticate as the app&#x27;s service account, for O(auth_method=ccg).</div>
                        <div>Mutually exclusive with O(user_id).</div>
                        <div>If not set, the value of the E(BOX_ENTERPRISE_ID) environment variable is used.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>name</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Name of the file in Box.</div>
                        <div>Defaults to the file name of O(src).</div>
                        <div>Mutually exclusive with O(path).</div>
                        <div>When O(state=absent), one of O(name) or O(path) is required.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>new_name</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Rename the file to this name.</div>
                        <div>Setting O(new_name), O(new_parent_id) or O(new_parent_path) renames or moves the existing Box file instead of uploading. If the file is already at the destination and no longer at its current location, nothing changes, so the task can run repeatedly.</div>
                        <div>Only valid with O(state=present).</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>new_parent_id</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Move the file into the folder with this ID.</div>
                        <div>Mutually exclusive with O(new_parent_path). See O(new_name).</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>new_parent_path</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Move the file into the folder at this path, for example V(/Archive/2025).</div>
                        <div>Mutually exclusive with O(new_parent_id). See O(new_name).</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>parent_id</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                        <b>Default:</b><br/><div style="color: blue">"0"</div>
                </td>
                <td>
                        <div>ID of the Box folder that holds the file. V(0) is the root <code>All Files</code> folder.</div>
                        <div>Mutually exclusive with O(path).</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>parents</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">boolean</span>
                    </div>
                </td>
                <td>
                        <ul style="margin: 0; padding: 0"><b>Choices:</b>
                                    <li><div style="color: blue"><b>no</b>&nbsp;&larr;</div></li>
                                    <li>yes</li>
                        </ul>
                </td>
                <td>
                        <div>When O(state=present), create any missing folders along O(path) or O(new_parent_path), like <code>mkdir -p</code>.</div>
                        <div>Without this, a missing folder along either path is an error.</div>
                        <div>Ignored when O(state=absent).</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>path</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Full path of the file in Box, starting at the root <code>All Files</code> folder, for example V(/Reports/2026/q4.pdf). The leading slash is optional.</div>
                        <div>The last name in the path is the file name, so it can differ from the name of O(src).</div>
                        <div>Each name along the path is matched without regard to case.</div>
                        <div>Mutually exclusive with O(name) and O(parent_id).</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>src</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">path</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Path to the local file to upload, on the host where the module runs.</div>
                        <div>Required when O(state=present), unless renaming or moving with O(new_name), O(new_parent_id) or O(new_parent_path).</div>
                        <div>Mutually exclusive with O(new_name), O(new_parent_id) and O(new_parent_path).</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>state</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                        <ul style="margin: 0; padding: 0"><b>Choices:</b>
                                    <li><div style="color: blue"><b>present</b>&nbsp;&larr;</div></li>
                                    <li>absent</li>
                        </ul>
                </td>
                <td>
                        <div>V(present) uploads the file if it is missing, or uploads a new version if its content differs.</div>
                        <div>V(absent) deletes the file if it exists. Box moves deleted files to the trash, where they can be restored until the trash is purged.</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>user_id</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>User ID to authenticate as a specific managed user, for O(auth_method=ccg).</div>
                        <div>Mutually exclusive with O(enterprise_id).</div>
                        <div>If not set, the value of the E(BOX_USER_ID) environment variable is used.</div>
                </td>
            </tr>
    </table>
    <br/>


Notes
-----

.. note::
   - New files larger than 50 MB are sent with Box's chunked upload API.
   - Uploading a new version of an existing file larger than 50 MB is not supported yet, and fails with an error instead of changing anything.
   - All modules in this collection belong to the ``kcjones91.box.box`` action group, so authentication can be set once with ``module_defaults``.


See Also
--------

.. seealso::

   :ref:`kcjones91.box.file_info_module`
      The official documentation on the **kcjones91.box.file_info** module.


Examples
--------

.. code-block:: yaml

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



Return Values
-------------
Common return values are documented `here <https://docs.ansible.com/ansible/latest/reference_appendices/common_return_values.html#common-return-values>`_, the following are the fields unique to this module:

.. raw:: html

    <table border=0 cellpadding=0 class="documentation-table">
        <tr>
            <th colspan="1">Key</th>
            <th>Returned</th>
            <th width="100%">Description</th>
        </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="return-"></div>
                    <b>action</b>
                    <a class="ansibleOptionLink" href="#return-" title="Permalink to this return value"></a>
                    <div style="font-size: small">
                      <span style="color: purple">string</span>
                    </div>
                </td>
                <td>always</td>
                <td>
                            <div>What the module did, or in check mode would do.</div>
                    <br/>
                        <div style="font-size: smaller"><b>Sample:</b></div>
                        <div style="font-size: smaller; color: blue; word-wrap: break-word; word-break: break-all;">new_version</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="return-"></div>
                    <b>file</b>
                    <a class="ansibleOptionLink" href="#return-" title="Permalink to this return value"></a>
                    <div style="font-size: small">
                      <span style="color: purple">dictionary</span>
                    </div>
                </td>
                <td>always</td>
                <td>
                            <div>The file after the change.</div>
                            <div>When O(state=absent), the file that was (or in check mode, would be) deleted, or an empty dict if it did not exist.</div>
                            <div>In check mode, when the file would be uploaded, only the local name, size and SHA-1 are known. If its parent folders would be created too, its <code>parent_id</code> is null.</div>
                    <br/>
                        <div style="font-size: smaller"><b>Sample:</b></div>
                        <div style="font-size: smaller; color: blue; word-wrap: break-word; word-break: break-all;">{&#x27;id&#x27;: &#x27;987654321&#x27;, &#x27;name&#x27;: &#x27;q4.pdf&#x27;, &#x27;parent_id&#x27;: &#x27;123456789&#x27;, &#x27;size&#x27;: 482133, &#x27;sha1&#x27;: &#x27;85136c79cbf9fe36bb9d05d0639c70c265c18d37&#x27;, &#x27;version_id&#x27;: &#x27;1122334455&#x27;, &#x27;modified_at&#x27;: &#x27;2026-12-02T18:00:00-08:00&#x27;}</div>
                </td>
            </tr>
    </table>
    <br/><br/>


Status
------


Authors
~~~~~~~

- Kyle Jones (@kcjones91)

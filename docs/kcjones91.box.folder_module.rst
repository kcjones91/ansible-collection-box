.. _kcjones91.box.folder_module:


********************
kcjones91.box.folder
********************

**Create, update or delete a Box folder**


Version added: 0.1.0

.. contents::
   :local:
   :depth: 1


Synopsis
--------
- Ensures a folder exists, or does not exist, in Box. Can also rename or move a folder.
- Identify the folder either by O(name) under O(parent_id), or by its full O(path).
- Idempotent. Folders are matched by name without regard to case, the same way Box enforces unique names.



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
                    <b>description</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>Description of the folder.</div>
                        <div>When set and different from the current description, the folder is updated.</div>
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
                        <div>Name of the folder.</div>
                        <div>Mutually exclusive with O(path). One of O(name) or O(path) is required.</div>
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
                        <div>Rename the folder to this name.</div>
                        <div>Setting O(new_name), O(new_parent_id) or O(new_parent_path) renames or moves the existing folder instead of creating one. If the folder is already at the destination and no longer at its current location, nothing changes, so the task can run repeatedly.</div>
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
                        <div>Move the folder into the folder with this ID.</div>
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
                        <div>Move the folder into the folder at this path, for example V(/Archive/2025).</div>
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
                        <div>ID of the parent folder. V(0) is the root <code>All Files</code> folder.</div>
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
                        <div>Ignored when O(state=absent); a folder whose parent does not exist is already absent.</div>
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
                        <div>Full path of the folder, starting at the root <code>All Files</code> folder, for example V(/Reports/2026). The leading slash is optional.</div>
                        <div>Each name along the path is matched without regard to case.</div>
                        <div>Mutually exclusive with O(name) and O(parent_id).</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>recursive</b>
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
                        <div>When O(state=absent), delete the folder even if it is not empty.</div>
                        <div>Without this, deleting a non-empty folder fails.</div>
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
                        <div>V(present) creates the folder if it does not exist.</div>
                        <div>V(absent) deletes the folder if it exists.</div>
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
   - All modules in this collection belong to the ``kcjones91.box.box`` action group, so authentication can be set once with ``module_defaults``.



Examples
--------

.. code-block:: yaml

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
                    <b>folder</b>
                    <a class="ansibleOptionLink" href="#return-" title="Permalink to this return value"></a>
                    <div style="font-size: small">
                      <span style="color: purple">dictionary</span>
                    </div>
                </td>
                <td>always</td>
                <td>
                            <div>The folder after the change, including after a rename or move.</div>
                            <div>When O(state=absent), the folder that was (or in check mode, would be) deleted, or an empty dict if it did not exist.</div>
                            <div>In check mode, when the folder would be created, only its name, parent and description are known. If its parent folders would be created too, its <code>parent_id</code> is null.</div>
                    <br/>
                        <div style="font-size: smaller"><b>Sample:</b></div>
                        <div style="font-size: smaller; color: blue; word-wrap: break-word; word-break: break-all;">{&#x27;id&#x27;: &#x27;123456789&#x27;, &#x27;name&#x27;: &#x27;Reports&#x27;, &#x27;description&#x27;: &#x27;Monthly reports&#x27;, &#x27;parent_id&#x27;: &#x27;0&#x27;, &#x27;created_at&#x27;: &#x27;2026-12-02T18:00:00-08:00&#x27;, &#x27;modified_at&#x27;: &#x27;2026-12-02T18:00:00-08:00&#x27;, &#x27;item_count&#x27;: 0}</div>
                </td>
            </tr>
    </table>
    <br/><br/>


Status
------


Authors
~~~~~~~

- Kyle Jones (@kcjones91)

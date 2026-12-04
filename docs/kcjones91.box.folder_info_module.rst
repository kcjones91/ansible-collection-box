.. _kcjones91.box.folder_info_module:


*************************
kcjones91.box.folder_info
*************************

**Get details and contents of a Box folder**


Version added: 0.1.0

.. contents::
   :local:
   :depth: 1


Synopsis
--------
- Returns a Box folder's details and the items it contains.
- Look the folder up by O(folder_id), by O(name) under O(parent_id), or by its full O(path).
- With none of these, returns the root ``All Files`` folder.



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
                    <b>folder_id</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">string</span>
                    </div>
                </td>
                <td>
                </td>
                <td>
                        <div>ID of the folder. V(0) is the root <code>All Files</code> folder.</div>
                        <div>Mutually exclusive with O(name) and O(path).</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="parameter-"></div>
                    <b>list_items</b>
                    <a class="ansibleOptionLink" href="#parameter-" title="Permalink to this option"></a>
                    <div style="font-size: small">
                        <span style="color: purple">boolean</span>
                    </div>
                </td>
                <td>
                        <ul style="margin: 0; padding: 0"><b>Choices:</b>
                                    <li>no</li>
                                    <li><div style="color: blue"><b>yes</b>&nbsp;&larr;</div></li>
                        </ul>
                </td>
                <td>
                        <div>Whether to return the folder&#x27;s items in RV(contents).</div>
                        <div>Large folders are paged through in full.</div>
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
                        <div>Name of the folder to find under O(parent_id), matched without regard to case.</div>
                        <div>Mutually exclusive with O(folder_id) and O(path).</div>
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
                        <div>ID of the folder to search in when using O(name).</div>
                        <div>Mutually exclusive with O(path).</div>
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
                        <div>Full path of the folder, starting at the root <code>All Files</code> folder, for example V(/Reports/2026). V(/) is the root folder. The leading slash is optional.</div>
                        <div>Each name along the path is matched without regard to case.</div>
                        <div>Mutually exclusive with O(folder_id), O(name) and O(parent_id).</div>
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

    - name: Look up a folder by path
      kcjones91.box.folder_info:
        path: /Reports/2026
      register: reports_2026

    - name: Look up a folder by ID
      kcjones91.box.folder_info:
        folder_id: "123456789"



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
                    <b>contents</b>
                    <a class="ansibleOptionLink" href="#return-" title="Permalink to this return value"></a>
                    <div style="font-size: small">
                      <span style="color: purple">list</span>
                       / <span style="color: purple">elements=dictionary</span>
                    </div>
                </td>
                <td>always</td>
                <td>
                            <div>Items in the folder (files, subfolders and web links).</div>
                            <div>Empty when O(list_items=false) or the folder was not found.</div>
                    <br/>
                        <div style="font-size: smaller"><b>Sample:</b></div>
                        <div style="font-size: smaller; color: blue; word-wrap: break-word; word-break: break-all;">[{&#x27;id&#x27;: &#x27;222&#x27;, &#x27;name&#x27;: &#x27;q4.pdf&#x27;, &#x27;type&#x27;: &#x27;file&#x27;}, {&#x27;id&#x27;: &#x27;333&#x27;, &#x27;name&#x27;: &#x27;drafts&#x27;, &#x27;type&#x27;: &#x27;folder&#x27;}]</div>
                </td>
            </tr>
            <tr>
                <td colspan="1">
                    <div class="ansibleOptionAnchor" id="return-"></div>
                    <b>exists</b>
                    <a class="ansibleOptionLink" href="#return-" title="Permalink to this return value"></a>
                    <div style="font-size: small">
                      <span style="color: purple">boolean</span>
                    </div>
                </td>
                <td>always</td>
                <td>
                            <div>Whether the folder was found. Only false when looking up by O(name) or O(path).</div>
                    <br/>
                        <div style="font-size: smaller"><b>Sample:</b></div>
                        <div style="font-size: smaller; color: blue; word-wrap: break-word; word-break: break-all;">True</div>
                </td>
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
                            <div>The folder&#x27;s details, or an empty dict if it was not found.</div>
                    <br/>
                        <div style="font-size: smaller"><b>Sample:</b></div>
                        <div style="font-size: smaller; color: blue; word-wrap: break-word; word-break: break-all;">{&#x27;id&#x27;: &#x27;123456789&#x27;, &#x27;name&#x27;: &#x27;Reports&#x27;, &#x27;description&#x27;: &#x27;Monthly reports&#x27;, &#x27;parent_id&#x27;: &#x27;0&#x27;, &#x27;created_at&#x27;: &#x27;2026-12-02T18:00:00-08:00&#x27;, &#x27;modified_at&#x27;: &#x27;2026-12-02T18:00:00-08:00&#x27;, &#x27;item_count&#x27;: 2}</div>
                </td>
            </tr>
    </table>
    <br/><br/>


Status
------


Authors
~~~~~~~

- Kyle Jones (@kcjones91)

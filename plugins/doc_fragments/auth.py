# -*- coding: utf-8 -*-
# Copyright (c) 2026 Kyle Jones
# GNU General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/gpl-3.0.txt)

"""Documentation fragment for Box authentication options."""

from __future__ import absolute_import, division, print_function


__metaclass__ = type


class ModuleDocFragment(object):
    """Shared authentication options for kcjones91.box modules."""

    DOCUMENTATION = r"""
options:
  auth_method:
    description:
      - How to authenticate to the Box API.
      - V(developer_token) uses a short-lived developer token from the Box developer console.
        Good for quick local testing; tokens expire after 60 minutes.
      - V(ccg) uses Client Credentials Grant with a Box server app. Use this for automation and CI.
      - When omitted, V(developer_token) is used if O(developer_token) is set, otherwise V(ccg).
    type: str
    choices: [developer_token, ccg]
  developer_token:
    description:
      - Box developer token.
      - If not set, the value of the E(BOX_DEVELOPER_TOKEN) environment variable is used.
    type: str
  client_id:
    description:
      - Client ID of the Box app, for O(auth_method=ccg).
      - If not set, the value of the E(BOX_CLIENT_ID) environment variable is used.
    type: str
  client_secret:
    description:
      - Client secret of the Box app, for O(auth_method=ccg).
      - If not set, the value of the E(BOX_CLIENT_SECRET) environment variable is used.
    type: str
  enterprise_id:
    description:
      - Enterprise ID to authenticate as the app's service account, for O(auth_method=ccg).
      - Mutually exclusive with O(user_id).
      - If not set, the value of the E(BOX_ENTERPRISE_ID) environment variable is used.
    type: str
  user_id:
    description:
      - User ID to authenticate as a specific managed user, for O(auth_method=ccg).
      - Mutually exclusive with O(enterprise_id).
      - If not set, the value of the E(BOX_USER_ID) environment variable is used.
    type: str
requirements:
  - box-sdk-gen >= 1.0.0
notes:
  - All modules in this collection belong to the C(kcjones91.box.box) action group,
    so authentication can be set once with C(module_defaults).
"""

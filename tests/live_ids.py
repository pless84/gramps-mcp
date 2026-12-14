# gramps-mcp - AI-Powered Genealogy Research & Management
# Copyright (C) 2025 cabout.me
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU Affero General Public License as published
# by the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU Affero General Public License for more details.
#
# You should have received a copy of the GNU Affero General Public License
# along with this program.  If not, see <https://www.gnu.org/licenses/>.

"""
Find real Gramps IDs in the tree under test.

Integration tests look records up by gramps_id. Fetching an ID from the
server, instead of hard-coding one like I0001, lets them run on any tree.
"""

import json
from typing import Dict, Optional

import pytest

from src.gramps_mcp.client import GrampsWebAPIClient

ENDPOINTS = {
    "person": "people",
    "family": "families",
    "event": "events",
    "place": "places",
    "source": "sources",
    "citation": "citations",
    "media": "media",
    "repository": "repositories",
    "note": "notes",
}


async def first_gramps_id(obj_type: str, rules: Optional[Dict] = None) -> Optional[str]:
    """
    Return the Gramps ID of the first record of a type, or None if none.

    Args:
        obj_type (str): Record type, e.g. "person" or "family".
        rules (Optional[Dict]): Gramps filter rules the record must match.

    Returns:
        Optional[str]: A Gramps ID such as "I0007", or None.
    """
    client = GrampsWebAPIClient()
    try:
        headers = await client._get_headers()
        response = await client.auth_manager.client.get(
            f"{client.base_url}/{ENDPOINTS[obj_type]}/",
            headers=headers,
            params={
                "pagesize": 1,
                "keys": "gramps_id",
                **({"rules": json.dumps(rules)} if rules else {}),
            },
        )
        response.raise_for_status()
        records = response.json()
        return records[0]["gramps_id"] if records else None
    finally:
        await client.close()


# A family with a father, a mother, at least one child and a marriage event,
# so every section of the family details can be checked.
COMPLETE_FAMILY_RULES = {
    "function": "and",
    "rules": [
        {"name": "HasEvent", "values": ["Marriage", "", "", "", ""]},
        {"name": "RegExpFatherName", "values": ["."], "regex": True},
        {"name": "RegExpMotherName", "values": ["."], "regex": True},
        {"name": "RegExpChildName", "values": ["."], "regex": True},
    ],
}


async def require_gramps_id(obj_type: str, rules: Optional[Dict] = None) -> str:
    """
    Like first_gramps_id, but skips the test when the tree has no such record.

    Args:
        obj_type (str): Record type, e.g. "person" or "family".
        rules (Optional[Dict]): Gramps filter rules the record must match.

    Returns:
        str: A Gramps ID that exists in the tree.
    """
    gramps_id = await first_gramps_id(obj_type, rules)
    if gramps_id is None:
        wanted = (
            f"{obj_type} records matching {rules}" if rules else f"{obj_type} records"
        )
        pytest.skip(f"No {wanted} in this tree")
    return gramps_id

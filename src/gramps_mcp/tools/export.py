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
GEDCOM export tool.

Asks Gramps Web to export the whole tree as GEDCOM and writes the file into
the folder named by GRAMPS_EXPORT_DIR. The file goes to disk, not into the
reply, because a tree's GEDCOM is far too large for a model's context.
"""

import asyncio
import json
import os
import re
from datetime import date
from pathlib import Path
from typing import Dict, List, Optional
from urllib.parse import urljoin, urlsplit

from mcp.types import TextContent

from ..client import GrampsAPIError, GrampsWebAPIClient
from .search_basic import with_client

EXPORT_DIR_ENV = "GRAMPS_EXPORT_DIR"
POLL_INTERVAL_SECONDS = 2.0
POLL_TIMEOUT_SECONDS = 300.0


def resolve_export_path(
    export_dir: str, filename: Optional[str], overwrite: bool
) -> Path:
    """
    Work out where the export goes, keeping it inside the export folder.

    Args:
        export_dir (str): Folder from GRAMPS_EXPORT_DIR.
        filename (Optional[str]): Bare file name; defaults to a dated name.
        overwrite (bool): Whether an existing file may be replaced.

    Returns:
        Path: Absolute path of the file to write.

    Raises:
        ValueError: If the folder is unset or missing, or the name is not a
            bare file name.
        FileExistsError: If the file exists and overwrite is False.
    """
    if not export_dir:
        raise ValueError(f"{EXPORT_DIR_ENV} is not set, so there is nowhere to write")
    folder = Path(export_dir).resolve()
    if not folder.is_dir():
        raise ValueError(f"{EXPORT_DIR_ENV} folder does not exist: {folder}")

    if filename is None:
        filename = f"gramps-export-{date.today().isoformat()}.ged"
    # Reason: the name comes from a model, so allow only a plain file name;
    # no folders, no "..", nothing that could land outside the export folder.
    if not re.fullmatch(r"[\w][\w.\- ]*", filename or ""):
        raise ValueError(f"Not a plain file name: {filename!r}")
    if not filename.lower().endswith(".ged"):
        filename += ".ged"

    path = folder / filename
    if path.parent != folder:
        raise ValueError(f"Not a plain file name: {filename!r}")
    if path.exists() and not overwrite:
        raise FileExistsError(f"{path} already exists (pass overwrite to replace it)")
    return path


def count_gedcom_records(text: str) -> Dict[str, int]:
    """
    Count people and families in GEDCOM text.

    Args:
        text (str): GEDCOM file content.

    Returns:
        Dict[str, int]: Counts keyed by record tag (INDI, FAM).
    """
    return {
        tag: len(re.findall(rf"^0 @[^@]+@ {tag}\b", text, flags=re.M))
        for tag in ("INDI", "FAM")
    }


def task_result_url(task: Dict) -> Optional[str]:
    """
    Find the download URL in a finished export task.

    Args:
        task (Dict): Task status from /api/tasks/<id>.

    Returns:
        Optional[str]: The file URL, or None if the task has none.
    """
    result = task.get("result_object")
    if result is None and isinstance(task.get("result"), str):
        try:
            result = json.loads(task["result"])
        except ValueError:
            result = None
    if isinstance(result, dict):
        return result.get("url")
    return None


def api_url(base: str, ref: str) -> str:
    """
    Resolve a URL from a Gramps Web response against the API base.

    Args:
        base (str): API base URL, e.g. "https://host/api/".
        ref (str): Relative or absolute URL from the server's reply.

    Returns:
        str: The absolute URL.

    Raises:
        GrampsAPIError: If the URL leaves the API's origin or path.
    """
    url = urljoin(base, ref)
    b, u = urlsplit(base), urlsplit(url)
    # Reason: requests carry the login token, so never follow a reply's URL
    # to another host, port, scheme or path outside the API.
    if (u.scheme, u.netloc) != (b.scheme, b.netloc) or not u.path.startswith(
        b.path.rstrip("/") + "/"
    ):
        raise GrampsAPIError(f"Refusing URL outside the Gramps API: {ref!r}")
    return url


async def _request(client: GrampsWebAPIClient, method: str, url: str):
    """Send an authenticated request and fail on HTTP errors."""
    headers = await client._get_headers()
    response = await client.auth_manager.client.request(method, url, headers=headers)
    if response.status_code == 401:
        # Reason: tokens expire; refresh once, as the shared client does.
        await client.auth_manager.authenticate()
        headers = await client._get_headers()
        response = await client.auth_manager.client.request(
            method, url, headers=headers
        )
    response.raise_for_status()
    return response


async def _export_url(client: GrampsWebAPIClient) -> str:
    """Start the export and return the URL of the finished file."""
    base = client.base_url.rstrip("/") + "/"
    response = await _request(client, "POST", urljoin(base, "exporters/ged/file"))
    body = response.json()

    # Without a task queue Gramps Web answers with the file at once.
    if body.get("url"):
        return api_url(base, body["url"])

    task = body.get("task") or {}
    task_url = task.get("href") or (task.get("id") and f"tasks/{task['id']}")
    if not task_url:
        raise GrampsAPIError(f"Unexpected export response: {body}")
    task_url = api_url(base, task_url)

    waited = 0.0
    while waited < POLL_TIMEOUT_SECONDS:
        status = (await _request(client, "GET", task_url)).json()
        state = status.get("state")
        if state == "SUCCESS":
            url = task_result_url(status)
            if not url:
                raise GrampsAPIError(f"Export finished without a file: {status}")
            return api_url(base, url)
        if state in ("FAILURE", "REVOKED"):
            raise GrampsAPIError(f"Export task {state.lower()}: {status.get('info')}")
        await asyncio.sleep(POLL_INTERVAL_SECONDS)
        waited += POLL_INTERVAL_SECONDS
    raise GrampsAPIError(f"Export did not finish within {POLL_TIMEOUT_SECONDS:.0f}s")


async def export_gedcom_tool(arguments: Dict) -> List[TextContent]:
    """
    Export the whole tree as GEDCOM into GRAMPS_EXPORT_DIR.

    Args:
        arguments (Dict): Optional "filename" and "overwrite".

    Returns:
        List[TextContent]: The path written and the counts of people and
        families, or an error message.
    """
    # Reason: check the target before connecting, so a bad name or a missing
    # folder fails fast without touching the server.
    try:
        path = resolve_export_path(
            os.environ.get(EXPORT_DIR_ENV, ""),
            arguments.get("filename"),
            bool(arguments.get("overwrite", False)),
        )
    except (ValueError, FileExistsError) as e:
        return [TextContent(type="text", text=f"Error: {e}")]
    return await _export_to(path)


@with_client
async def _export_to(client, path: Path) -> List[TextContent]:
    """Run the export and write it to path."""
    try:
        file_url = await _export_url(client)
        text = (await _request(client, "GET", file_url)).text
        if not text.startswith("0 HEAD"):
            raise GrampsAPIError("Downloaded file is not GEDCOM")

        # Reason: write to a temporary name first so a failed write never
        # leaves a half file under the final name.
        tmp = path.with_suffix(".ged.part")
        tmp.write_text(text, encoding="utf-8")
        tmp.replace(path)

        counts = count_gedcom_records(text)
        message = (
            f"Exported GEDCOM to {path} ({len(text.encode('utf-8')):,} bytes, "
            f"{counts['INDI']} people (INDI), {counts['FAM']} families (FAM))."
        )
        return [TextContent(type="text", text=message)]
    except GrampsAPIError as e:
        return [TextContent(type="text", text=f"Error: {e}")]
    except Exception as e:
        return [TextContent(type="text", text=f"Error: GEDCOM export failed: {e}")]

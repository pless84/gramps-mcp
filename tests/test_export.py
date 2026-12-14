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

"""Tests for the export_gedcom tool."""

import os
from pathlib import Path

import pytest
from dotenv import load_dotenv

from src.gramps_mcp.client import GrampsAPIError
from src.gramps_mcp.tools.export import (
    api_url,
    count_gedcom_records,
    export_gedcom_tool,
    resolve_export_path,
    task_result_url,
)

load_dotenv()

SAMPLE_GEDCOM = (
    "0 HEAD\n1 SOUR Gramps\n0 @I0001@ INDI\n1 NAME Ane /Hansen/\n"
    "0 @I0002@ INDI\n0 @F0001@ FAM\n1 WIFE @I0001@\n0 TRLR\n"
)


@pytest.mark.unit
class TestResolveExportPath:
    def test_default_name_is_dated_ged(self, tmp_path):
        path = resolve_export_path(str(tmp_path), None, overwrite=False)
        assert path.parent == tmp_path
        assert path.name.startswith("gramps-export-")
        assert path.suffix == ".ged"

    def test_adds_ged_suffix(self, tmp_path):
        assert resolve_export_path(str(tmp_path), "tree", False).name == "tree.ged"

    @pytest.mark.parametrize(
        "bad", ["../escape.ged", "sub/dir.ged", "/etc/x.ged", ".ged", ""]
    )
    def test_rejects_paths_outside_dir(self, tmp_path, bad):
        with pytest.raises(ValueError):
            resolve_export_path(str(tmp_path), bad, False)

    def test_refuses_to_overwrite(self, tmp_path):
        (tmp_path / "tree.ged").write_text("old")
        with pytest.raises(FileExistsError):
            resolve_export_path(str(tmp_path), "tree.ged", False)
        assert resolve_export_path(str(tmp_path), "tree.ged", True).name == "tree.ged"

    def test_requires_existing_dir(self, tmp_path):
        with pytest.raises(ValueError):
            resolve_export_path(str(tmp_path / "missing"), "tree.ged", False)

    def test_requires_dir_setting(self):
        with pytest.raises(ValueError):
            resolve_export_path("", "tree.ged", False)


@pytest.mark.unit
class TestGedcomHelpers:
    def test_counts_records(self):
        assert count_gedcom_records(SAMPLE_GEDCOM) == {"INDI": 2, "FAM": 1}

    def test_task_result_url_from_object(self):
        task = {
            "state": "SUCCESS",
            "result_object": {"url": "/api/exporters/ged/file/processed/a.ged"},
        }
        assert task_result_url(task) == "/api/exporters/ged/file/processed/a.ged"

    def test_task_result_url_from_json_string(self):
        task = {
            "state": "SUCCESS",
            "result": '{"url": "/api/exporters/ged/file/processed/b.ged"}',
        }
        assert task_result_url(task) == "/api/exporters/ged/file/processed/b.ged"

    def test_task_result_url_missing(self):
        assert task_result_url({"state": "SUCCESS"}) is None


@pytest.mark.unit
class TestApiUrl:
    BASE = "https://gramps.example.org/api/"

    @pytest.mark.parametrize(
        "ref",
        ["/api/tasks/abc", "exporters/ged/file", "https://gramps.example.org/api/x"],
    )
    def test_allows_same_origin(self, ref):
        assert api_url(self.BASE, ref).startswith("https://gramps.example.org/api/")

    @pytest.mark.parametrize(
        "ref",
        [
            "https://evil.example/api/x",
            "//evil.example/api/x",
            "http://gramps.example.org/api/x",
            "https://gramps.example.org:8443/api/x",
            "/other/path",
        ],
    )
    def test_rejects_other_origins(self, ref):
        with pytest.raises(GrampsAPIError):
            api_url(self.BASE, ref)


@pytest.mark.unit
async def test_tool_reports_missing_export_dir(monkeypatch):
    monkeypatch.delenv("GRAMPS_EXPORT_DIR", raising=False)
    result = await export_gedcom_tool({"filename": "tree.ged"})
    assert "GRAMPS_EXPORT_DIR" in result[0].text


@pytest.mark.integration
@pytest.mark.skipif(not os.getenv("GRAMPS_API_URL"), reason="needs a Gramps Web API")
async def test_export_writes_gedcom(tmp_path, monkeypatch):
    """Read-only against the real tree: exports and writes a GEDCOM file."""
    monkeypatch.setenv("GRAMPS_EXPORT_DIR", str(tmp_path))
    result = await export_gedcom_tool({"filename": "integration-test.ged"})
    text = result[0].text
    out = Path(tmp_path) / "integration-test.ged"
    assert out.exists(), text
    data = out.read_text(encoding="utf-8")
    assert data.startswith("0 HEAD")
    assert "INDI" in text and str(out) in text

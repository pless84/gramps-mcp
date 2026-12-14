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

"""Unit tests for find_type filters and 422 error messages (no API needed)."""

import httpx
import pytest
from pydantic import ValidationError

from src.gramps_mcp.client import format_http_error
from src.gramps_mcp.models.parameters.base_params import BaseGetMultipleParams
from src.gramps_mcp.models.parameters.simple_params import SimpleFindParams
from src.gramps_mcp.tools.search_basic import build_find_params


def _error(status, body):
    request = httpx.Request("GET", "https://gramps.example.org/api/people/")
    response = httpx.Response(status, json=body, request=request)
    return httpx.HTTPStatusError("err", request=request, response=response)


@pytest.mark.unit
class TestSimpleFindParams:
    def test_accepts_gramps_id_alone(self):
        p = SimpleFindParams(type="person", gramps_id="I0007")
        assert p.gql is None and p.rules is None

    def test_accepts_rules_alone(self):
        rules = '{"rules": [{"name": "HasIdOf", "values": ["I0007"]}]}'
        assert SimpleFindParams(type="person", rules=rules).rules == rules

    def test_rejects_rules_that_are_not_json(self):
        with pytest.raises(ValidationError):
            SimpleFindParams(type="person", rules="HasIdOf I0007")

    def test_requires_a_filter(self):
        with pytest.raises(ValidationError):
            SimpleFindParams(type="person")


@pytest.mark.unit
class TestBuildFindParams:
    def test_passes_only_given_filters(self):
        params = build_find_params(
            SimpleFindParams(type="person", gramps_id="I0007", max_results=1)
        )
        assert params == {"gramps_id": "I0007", "pagesize": 1}

    def test_rules_reach_the_api_params(self):
        rules = '{"rules": [{"name": "HasIdOf", "values": ["I0007"]}]}'
        params = build_find_params(SimpleFindParams(type="person", rules=rules))
        assert BaseGetMultipleParams(**params).rules == rules


@pytest.mark.unit
class TestFormatHttpError:
    def test_422_keeps_server_message(self):
        body = {"error": {"code": 422, "message": "query: gql: Unknown field."}}
        message = format_http_error(_error(422, body))
        assert "gql: Unknown field" in message

    def test_422_without_body(self):
        request = httpx.Request("GET", "https://gramps.example.org/api/people/")
        response = httpx.Response(422, text="", request=request)
        error = httpx.HTTPStatusError("err", request=request, response=response)
        assert format_http_error(error) == "Invalid data provided."

    def test_404(self):
        assert format_http_error(_error(404, {})) == "Record not found."

"""
Integration tests for basic search tools using real Gramps API.

Tests search_people, search_families, search_events, search_places, 
search_sources, search_media, and search_all tools.
"""


import pytest
from dotenv import load_dotenv
from mcp.types import TextContent

from tests.live_ids import require_gramps_id
from src.gramps_mcp.tools.search_basic import (
    find_anything_tool,
    find_type_tool,
)

# Load environment variables
load_dotenv()


class TestFindPersonTool:
    """Test find_type_tool functionality for person with real API."""
    
    @pytest.mark.asyncio
    async def test_find_person(self):
        """Test people search by gramps_id."""
        gramps_id = await require_gramps_id("person")
        result = await find_type_tool({
            "type": "person",
            "gramps_id": gramps_id,
            "max_results": 3,
        })
        
        print("\n--- FIND PERSON RESULT ---")
        print(result[0].text)
        print("--- END ---\n")
        
        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "error" not in result[0].text.lower(), f"Error found in response: {result[0].text}"
        assert "Found" in result[0].text or "No people found" in result[0].text
        assert gramps_id in result[0].text
        
        # Assert max_results is respected - count actual result entries
        if "Found" in result[0].text and "No people found" not in result[0].text:
            # Count the number of "• **" entries which indicate individual results
            result_count = result[0].text.count("• **")
            assert result_count <= 3, f"Expected max 3 results, got {result_count}"


class TestFindFamilyTool:
    """Test find_type_tool functionality for family with real API."""
    
    @pytest.mark.asyncio
    async def test_find_family(self):
        """Test families search by gramps_id."""
        gramps_id = await require_gramps_id("family")
        result = await find_type_tool({
            "type": "family",
            "gramps_id": gramps_id,
            "max_results": 3
        })
        
        print("\n--- FIND FAMILY RESULT ---")
        print(result[0].text)
        print("--- END ---\n")
        
        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "error" not in result[0].text.lower(), f"Error found in response: {result[0].text}"
        assert "Found" in result[0].text or "No families found" in result[0].text
        assert gramps_id in result[0].text
        
        # Assert max_results is respected - count actual result entries
        if "Found" in result[0].text and "No families found" not in result[0].text:
            # Count the number of "• **" entries which indicate individual results
            result_count = result[0].text.count("• **")
            assert result_count <= 3, f"Expected max 3 results, got {result_count}"


class TestFindEventTool:
    """Test find_type_tool functionality for event with real API."""
    
    @pytest.mark.asyncio
    async def test_find_event(self):
        """Test events search by gramps_id."""
        gramps_id = await require_gramps_id("event")
        result = await find_type_tool({
            "type": "event",
            "gramps_id": gramps_id,
            "max_results": 3
        })
        
        print("\n--- FIND EVENT RESULT ---")
        print(result[0].text)
        print("--- END ---\n")
        
        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "error" not in result[0].text.lower(), f"Error found in response: {result[0].text}"
        assert "Found" in result[0].text or "No events found" in result[0].text
        assert gramps_id in result[0].text
        
        # Assert max_results is respected - count actual result entries
        if "Found" in result[0].text and "No events found" not in result[0].text:
            # Count the number of "• **" entries which indicate individual results
            result_count = result[0].text.count("• **")
            assert result_count <= 3, f"Expected max 3 results, got {result_count}"


class TestFindByRules:
    """Test find_type_tool with JSON filter rules against the real API."""

    @pytest.mark.asyncio
    async def test_find_events_by_type_rule(self):
        """A HasType rule returns only events of that type."""
        result = await find_type_tool({
            "type": "event",
            "rules": '{"rules": [{"name": "HasType", "values": ["Birth"]}]}',
            "max_results": 3,
        })
        text = result[0].text
        assert "error" not in text.lower(), text
        if "Found" in text:
            assert "Birth" in text
            assert "Death:" not in text


class TestFindPlaceTool:
    """Test find_type_tool functionality for place with real API."""
    
    @pytest.mark.asyncio
    async def test_find_place(self):
        """Test places search by gramps_id."""
        gramps_id = await require_gramps_id("place")
        result = await find_type_tool({
            "type": "place",
            "gramps_id": gramps_id,
            "max_results": 3
        })
        
        print("\n--- FIND PLACE RESULT ---")
        print(result[0].text)
        print("--- END ---\n")
        
        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "error" not in result[0].text.lower(), f"Error found in response: {result[0].text}"
        assert "Found" in result[0].text or "No places found" in result[0].text
        assert gramps_id in result[0].text
        
        # Assert max_results is respected - count actual result entries
        if "Found" in result[0].text and "No places found" not in result[0].text:
            # Count the number of "• **" entries which indicate individual results
            result_count = result[0].text.count("• **")
            assert result_count <= 3, f"Expected max 3 results, got {result_count}"


class TestFindSourceTool:
    """Test find_type_tool functionality for source with real API."""
    
    @pytest.mark.asyncio
    async def test_find_source(self):
        """Test sources search by gramps_id."""
        gramps_id = await require_gramps_id("source")
        result = await find_type_tool({
            "type": "source",
            "gramps_id": gramps_id,
            "max_results": 3
        })
        
        print("\n--- FIND SOURCE RESULT ---")
        print(result[0].text)
        print("--- END ---\n")
        
        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "error" not in result[0].text.lower(), f"Error found in response: {result[0].text}"
        assert "Found" in result[0].text or "No sources found" in result[0].text
        assert gramps_id in result[0].text
        
        # Assert max_results is respected - count actual result entries
        if "Found" in result[0].text and "No sources found" not in result[0].text:
            # Count the number of "• **" entries which indicate individual results
            result_count = result[0].text.count("• **")
            assert result_count <= 3, f"Expected max 3 results, got {result_count}"


class TestFindRepositoryTool:
    """Test find_type_tool functionality for repository with real API."""
    
    @pytest.mark.asyncio
    async def test_find_repository(self):
        """Test repositories search by gramps_id."""
        gramps_id = await require_gramps_id("repository")
        result = await find_type_tool({
            "type": "repository",
            "gramps_id": gramps_id,
            "max_results": 3
        })
        
        print("\n--- FIND REPOSITORY RESULT ---")
        print(result[0].text)
        print("--- END ---\n")
        
        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "error" not in result[0].text.lower(), f"Error found in response: {result[0].text}"
        assert "Found" in result[0].text or "No repositories found" in result[0].text
        assert gramps_id in result[0].text
        
        # Assert max_results is respected - count actual result entries
        if "Found" in result[0].text and "No repositories found" not in result[0].text:
            # Count the number of "• **" entries which indicate individual results
            result_count = result[0].text.count("• **")
            assert result_count <= 3, f"Expected max 3 results, got {result_count}"


class TestFindCitationTool:
    """Test find_type_tool functionality for citation with real API."""
    
    @pytest.mark.asyncio
    async def test_find_citation(self):
        """Test citations search by gramps_id."""
        gramps_id = await require_gramps_id("citation")
        result = await find_type_tool({
            "type": "citation",
            "gramps_id": gramps_id,
            "max_results": 3
        })
        
        print("\n--- FIND CITATION RESULT ---")
        print(result[0].text)
        print("--- END ---\n")
        
        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "error" not in result[0].text.lower(), f"Error found in response: {result[0].text}"
        assert "Found" in result[0].text or "No citations found" in result[0].text
        assert gramps_id in result[0].text
        
        # Assert max_results is respected - count actual result entries
        if "Found" in result[0].text and "No citations found" not in result[0].text:
            # Count the number of "• **" entries which indicate individual results
            result_count = result[0].text.count("• **")
            assert result_count <= 3, f"Expected max 3 results, got {result_count}"


class TestFindMediaTool:
    """Test find_type_tool functionality for media with real API."""
    
    @pytest.mark.asyncio
    async def test_find_media(self):
        """Test media search by gramps_id."""
        gramps_id = await require_gramps_id("media")
        result = await find_type_tool({
            "type": "media",
            "gramps_id": gramps_id,
            "max_results": 3
        })
        
        print("\n--- FIND MEDIA RESULT ---")
        print(result[0].text)
        print("--- END ---\n")
        
        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "error" not in result[0].text.lower(), f"Error found in response: {result[0].text}"
        assert "Found" in result[0].text or "No media files found" in result[0].text
        assert gramps_id in result[0].text
        
        # Assert max_results is respected - count actual result entries
        if "Found" in result[0].text and "No media files found" not in result[0].text:
            # Count the number of "• **" entries which indicate individual results
            result_count = result[0].text.count("• **")
            assert result_count <= 3, f"Expected max 3 results, got {result_count}"


class TestFindNoteTool:
    """Test find_type_tool functionality for note with real API."""
    
    @pytest.mark.asyncio
    @pytest.mark.asyncio
    async def test_find_note(self):
        """Test notes search by gramps_id."""
        gramps_id = await require_gramps_id("note")
        result = await find_type_tool({
            "type": "note",
            "gramps_id": gramps_id,
            "max_results": 3
        })
        
        print("\n--- FIND NOTE RESULT ---")
        print(result[0].text)
        print("--- END ---\n")
        
        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "error" not in result[0].text.lower(), f"Error found in response: {result[0].text}"
        assert "Found" in result[0].text or "No notes found" in result[0].text
        assert gramps_id in result[0].text
        
        # Assert max_results is respected - count actual result entries
        if "Found" in result[0].text and "No notes found" not in result[0].text:
            # Count the number of "• **" entries which indicate individual results
            result_count = result[0].text.count("• **")
            assert result_count <= 3, f"Expected max 3 results, got {result_count}"


class TestFindAnythingTool:
    """Test find_anything_tool functionality with real API."""
    
    @pytest.mark.asyncio
    async def test_find_anything(self):
        """Test search across all object types with query."""
        # Reason: search for a person's ID, which every tree has, rather than
        # a name that only exists in the Gramps example tree.
        gramps_id = await require_gramps_id("person")
        result = await find_anything_tool({
            "query": gramps_id,
            "max_results": 3
        })
        
        print("\n--- FIND ANYTHING RESULT ---")
        print(result[0].text)
        print("--- END ---\n")
        
        assert len(result) == 1
        assert isinstance(result[0], TextContent)
        assert "error" not in result[0].text.lower(), f"Error found in response: {result[0].text}"
        assert "Found" in result[0].text and "records matching" in result[0].text
        assert gramps_id in result[0].text
        
        # Assert max_results is respected - count actual result entries
        if "Found" in result[0].text and "No records found" not in result[0].text:
            # Count the number of "• **" entries which indicate individual results
            result_count = result[0].text.count("• **")
            assert result_count <= 3, f"Expected max 3 results, got {result_count}"


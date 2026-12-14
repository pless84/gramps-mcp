"""
Integration tests for detailed search tools using real Gramps API.

Tests get_person_details and get_family_details tools that provide comprehensive structured data.
"""

import re

import pytest
from dotenv import load_dotenv
from mcp.types import TextContent

from src.gramps_mcp.tools.search_basic import find_type_tool
from tests.live_ids import COMPLETE_FAMILY_RULES, require_gramps_id
from src.gramps_mcp.tools.search_details import get_type_tool

# Load environment variables
load_dotenv()

def extract_gramps_id_from_search(search_text: str):
    """Extract gramps_id from search result text."""
    # Format: Name (gender) - gramps_id - [handle]
    id_match = re.search(r"\([FM]\) - ([^-]+) - \[", search_text)
    
    if id_match:
        return id_match.group(1).strip()
    return None


@pytest.mark.asyncio
async def test_get_person_tool():
    """Test get_type_tool provides comprehensive person data with timeline."""
    
    # Use a person that exists in this tree - first find the handle
    gramps_id = await require_gramps_id("person")
    search_result = await find_type_tool({
        "type": "person",
        "gramps_id": gramps_id,
    })
    
    # Extract handle from search results
    search_text = search_result[0].text
    if "Found" in search_text and "Found 0" not in search_text:
        lines = search_text.split('\n')
        for line in lines:
            if "[" in line and "]" in line and gramps_id in line:
                # Extract handle from brackets
                start = line.rfind("[")
                end = line.rfind("]")
                handle = line[start+1:end]
                
                # Get comprehensive details report for that person
                result = await get_type_tool({
                    "type": "person",
                    "handle": handle,
                })
                
                assert len(result) == 1
                assert isinstance(result[0], TextContent)
                
                text = result[0].text
                # Print complete output without truncation
                for line in text.split('\n'):
                    print(line)
                
                # Should be substantial structured data content
                assert isinstance(text, str)
                assert len(text.strip()) > 50  # Should have basic content
                
                # Should contain structured person header: Name (Gender) - ID - [handle]
                assert f" - {gramps_id} - [{handle}]" in text
                assert "(" in text and ")" in text  # Should have gender in parentheses
                
                # Should contain at least one of these life events
                has_life_events = "Born:" in text or "Died:" in text
                assert has_life_events, "Should have at least Born: or Died: information"
                
                # Should contain family relationships 
                assert "RELATIONS:" in text, "Should have relations section"
                assert "Parents:" in text, "Should have parents section"
                
                # Should contain timeline section with structured data
                assert "TIMELINE:" in text, "Should have timeline section"
                
                # Timeline events should include participant information in new format
                timeline_section = text.split("TIMELINE:")[1]
                # Should have events in format: date (place) - eventID : eventType, participantName participantID, role
                # Reason: match the shape, not an "I" prefix; trees use other ID prefixes.
                assert re.search(r" - [A-Z]+\d+ : [^,\n]+, .+ [A-Z]+\d+, \w+", timeline_section), "Timeline events should include participant info in new format"
                
                # Should have attached media or notes properly formatted
                assert "Attached media:" in text, "Should have attached media"
                assert "Attached notes:" in text, "Should have attached notes"
                break
        else:
            pytest.skip(f"Person {gramps_id} not found in search results")
    else:
        pytest.skip(f"Person {gramps_id} not found in tree")


@pytest.mark.asyncio
async def test_get_person_by_gramps_id():
    """Test get_type_tool with gramps_id parameter (no handle)."""
    
    # Test getting person details using gramps_id directly
    gramps_id = await require_gramps_id("person")
    result = await get_type_tool({
        "type": "person",
        "gramps_id": gramps_id,
    })
    
    assert len(result) == 1
    assert isinstance(result[0], TextContent)
    
    text = result[0].text
    print(f"Result: {text}")
    
    # Should contain the person's details, not a lookup error
    assert f" - {gramps_id} - [" in text
    assert len(text.strip()) > 50  # Should have substantial content
    

@pytest.mark.asyncio
async def test_get_family_tool():
    """Test get_type_tool provides comprehensive family data with timeline."""
    
    # Use a family with parents, children and a marriage - first find the handle
    gramps_id = await require_gramps_id("family", COMPLETE_FAMILY_RULES)
    search_result = await find_type_tool({
        "type": "family",
        "gramps_id": gramps_id,
    })
    
    # Extract handle from search results
    search_text = search_result[0].text
    if "Found" in search_text and "Found 0" not in search_text:
        lines = search_text.split('\n')
        for line in lines:
            if "[" in line and "]" in line and gramps_id in line:
                # Extract handle from brackets
                start = line.rfind("[")
                end = line.rfind("]")
                handle = line[start+1:end]
                
                # Get comprehensive family group report for that family
                result = await get_type_tool({
                    "type": "family",
                    "handle": handle,
                })
                
                assert len(result) == 1
                assert isinstance(result[0], TextContent)
                
                text = result[0].text
                # Print complete output without truncation
                for line in text.split('\n'):
                    print(line)
                
                # Should be substantial structured data content
                assert isinstance(text, str)
                assert len(text.strip()) > 50  # Should have basic content
                
                # Should contain structured family header with ID and handle
                assert f"{gramps_id} - [{handle}]" in text
                
                # Should contain parent information or children
                has_family_members = "Father:" in text or "Mother:" in text or "CHILDREN:" in text
                assert has_family_members, "Should have at least one family member listed"
                
                # Should have father properly formatted
                assert "Father:" in text, "Should have father information"
                father_line = text.split("Father:")[1].split("\n")[0]
                assert " (" in father_line and ") - " in father_line, "Father should be in Name (Gender) - ID format"
                
                # Should have mother properly formatted
                assert "Mother:" in text, "Should have mother information"
                mother_line = text.split("Mother:")[1].split("\n")[0]
                assert " (" in mother_line and ") - " in mother_line, "Mother should be in Name (Gender) - ID format"
                
                # Should contain marriage information
                assert "Married:" in text, "Should have marriage information"
                marriage_section = text.split("Married:")[1].split("TIMELINE:")[0].strip()
                assert marriage_section, "Marriage should have date or place"
                
                # Should have children properly listed
                assert "Children:" in text or "CHILDREN:" in text, "Should have children information"
                children_section = text.split("Children:")[1] if "Children:" in text else text.split("CHILDREN:")[1]
                assert " (" in children_section and ") - " in children_section, "Children should be in Name (Gender) - ID format"
                
                # Should contain timeline section
                assert "TIMELINE:" in text, "Should have timeline section"
                
                # Timeline events should include participant information in new format
                timeline_section = text.split("TIMELINE:")[1]
                # Should have events in format: date (place) - eventID : eventType, participantName participantID, role
                # Reason: match the shape, not an "I" prefix; trees use other ID prefixes.
                assert re.search(r" - [A-Z]+\d+ : [^,\n]+, .+ [A-Z]+\d+, \w+", timeline_section), "Timeline events should include participant info in new format"
                
                # Should have attached media or notes properly formatted
                assert "Attached media:" in text, "Should have attached media"
                assert "Attached notes:" in text, "Should have attached notes"
                break
        else:
            pytest.skip(f"Family {gramps_id} not found in search results")
    else:
        pytest.skip(f"Family {gramps_id} not found in tree")

@pytest.mark.asyncio
@pytest.mark.parametrize("obj_type", ["person", "family"])
async def test_get_type_with_attached_note(obj_type):
    """get_type shows the note text for records that have notes (read-only)."""
    search_result = await find_type_tool({
        "type": obj_type,
        # Reason: not an ID lookup, so use a rule: records with more than 0 notes.
        "rules": '{"rules": [{"name": "HasNote", "values": ["0", "greater than"]}]}',
        "max_results": 1,
    })
    search_text = search_result[0].text
    id_match = re.search(r" - ([A-Z]\d+) - \[", search_text)
    if not id_match:
        pytest.skip(f"No {obj_type} with notes in this tree")

    result = await get_type_tool({"type": obj_type, "gramps_id": id_match.group(1)})
    text = result[0].text

    assert "Unexpected error" not in text, text
    assert "Attached notes:" in text
    notes_section = text.split("Attached notes:")[1]
    # Reason: the old code showed "Note (<handle>)" for families when it failed.
    assert re.search(r"- \S.*\(N\d+\)", notes_section), notes_section

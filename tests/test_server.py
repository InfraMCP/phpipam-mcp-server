"""Tests for MCP tool behaviour on phpIPAM "not found" responses.

phpIPAM answers HTTP 404 both for a bad ID and for a query that matches
nothing. List and search tools should report the empty-result case as "no
results", while real failures (auth, network) must still surface as errors.

The tools are called directly with ``make_request`` patched, so the tests run
offline.
"""

from unittest.mock import patch

import pytest

from phpipam_mcp_server import server
from phpipam_mcp_server.client import PhpIpamError

NOT_FOUND = PhpIpamError("Resource not found.", kind="notfound")

# (tool function, arguments, text that must appear in the empty-result message)
EMPTY_CASES = [
    (server.list_sections, {}, "No sections found"),
    (
        server.get_section_subnets,
        {"section_id": "91"},
        "No subnets found in section 91",
    ),
    (server.search_addresses, {"ip_or_hostname": "10.0.0.9"}, "No addresses found"),
    (server.search_hostname, {"hostname": "nohost"}, "No addresses found"),
    (server.search_subnets, {"query": "10.9.9.0/24"}, "No subnets found"),
    (server.list_vlans, {}, "No VLANs found"),
    (server.list_vrfs, {}, "No VRFs found"),
    (server.list_locations, {}, "No locations found"),
    (server.list_nameservers, {}, "No nameservers found"),
]


@pytest.mark.parametrize("tool,kwargs,expected", EMPTY_CASES)
def test_not_found_is_reported_as_no_results(tool, kwargs, expected):
    with patch("phpipam_mcp_server.server.make_request", side_effect=NOT_FOUND):
        result = tool(**kwargs)
    assert expected in result
    assert "Resource not found" not in result


@pytest.mark.parametrize("tool,kwargs,_expected", EMPTY_CASES)
def test_auth_failure_is_still_an_error(tool, kwargs, _expected):
    err = PhpIpamError("Authentication failed.", kind="auth")
    with patch("phpipam_mcp_server.server.make_request", side_effect=err):
        result = tool(**kwargs)
    assert result.startswith("Authentication failed")


@pytest.mark.parametrize("tool,kwargs,_expected", EMPTY_CASES)
def test_network_failure_is_still_an_error(tool, kwargs, _expected):
    err = PhpIpamError("Connection failed.", kind="network")
    with patch("phpipam_mcp_server.server.make_request", side_effect=err):
        result = tool(**kwargs)
    assert result.startswith("Connection failed")


def test_subnet_details_not_found_stays_an_error():
    """A single-subnet lookup has no 'empty' case: a missing ID is an error."""
    with patch("phpipam_mcp_server.server.make_request", side_effect=NOT_FOUND):
        result = server.get_subnet_details(subnet_id="9999")
    assert "Resource not found" in result

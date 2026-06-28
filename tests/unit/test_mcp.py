import json
import pytest
from mcp_server import get_legal_clauses

def test_get_legal_clauses():
    res_json = get_legal_clauses()
    res = json.loads(res_json)
    assert "clauses" in res
    assert len(res["clauses"]) >= 5
    
    ids = [c["id"] for c in res["clauses"]]
    assert "lease_duration" in ids
    assert "disaster_relief" in ids
    assert "inheritance_rights" in ids

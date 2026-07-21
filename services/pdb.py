"""
Protein Data Bank (PDB) search service.
Uses RCSB's free Search API (no API key required).
Docs: https://search.rcsb.org/index.html#search-api
"""

import requests

SEARCH_URL = "https://search.rcsb.org/rcsbsearch/v2/query"
DATA_URL = "https://data.rcsb.org/rest/v1/core/entry"


def search_pdb(query: str, max_results: int = 3) -> list[dict]:
    """
    Search the Protein Data Bank for a protein/gene name and return
    a list of structures with ID, title, resolution, and a link.
    """
    search_body = {
        "query": {
            "type": "terminal",
            "service": "full_text",
            "parameters": {"value": query},
        },
        "return_type": "entry",
        "request_options": {
            "paginate": {"start": 0, "rows": max_results}
        },
    }

    response = requests.post(SEARCH_URL, json=search_body, timeout=15)

    # RCSB returns 204 No Content when there are zero matches
    if response.status_code == 204:
        return []
    response.raise_for_status()

    result_data = response.json()
    entry_ids = [item["identifier"] for item in result_data.get("result_set", [])]

    structures = []
    for pdb_id in entry_ids:
        try:
            detail_response = requests.get(f"{DATA_URL}/{pdb_id}", timeout=15)
            detail_response.raise_for_status()
            detail = detail_response.json()

            title = detail.get("struct", {}).get("title", "No title available")

            resolution_list = detail.get("rcsb_entry_info", {}).get(
                "resolution_combined", []
            )
            resolution = f"{resolution_list[0]} Å" if resolution_list else "Not available"

            method = detail.get("exptl", [{}])[0].get("method", "Unknown method")

            # Real initial release date from RCSB's structured data
            released = detail.get("rcsb_accession_info", {}).get(
                "initial_release_date", ""
            )
            released_display = released[:10] if released else "Not available"

            structures.append({
                "pdb_id": pdb_id,
                "title": title,
                "resolution": resolution,
                "method": method,
                "released": released_display,
                "url": f"https://www.rcsb.org/structure/{pdb_id}",
            })
        except (requests.RequestException, KeyError, IndexError):
            # Skip any entry that fails to fetch details rather than crashing
            continue

    return structures

"""
UniProt search service.
Uses UniProt's free REST API (no API key required).
Docs: https://www.uniprot.org/help/api
"""

import requests

BASE_URL = "https://rest.uniprot.org/uniprotkb/search"


def search_uniprot(query: str, max_results: int = 3) -> list[dict]:
    """
    Search UniProt for a protein/gene name and return a list of entries
    with function, organism, gene name, sequence length, and a link.
    """
    params = {
        "query": query,
        "format": "json",
        "size": max_results,
        "fields": "accession,id,protein_name,gene_names,organism_name,length,cc_function,sequence",
    }

    response = requests.get(BASE_URL, params=params, timeout=15)
    response.raise_for_status()
    data = response.json()

    entries = []
    for result in data.get("results", []):
        accession = result.get("primaryAccession", "")

        protein_desc = result.get("proteinDescription", {})
        recommended = protein_desc.get("recommendedName", {})
        protein_name = recommended.get("fullName", {}).get("value", "Unknown protein")

        genes = result.get("genes", [])
        gene_name = genes[0].get("geneName", {}).get("value", "Unknown gene") if genes else "Unknown gene"

        organism = result.get("organism", {}).get("scientificName", "Unknown organism")

        length = result.get("sequence", {}).get("length", "Unknown")

        # Molecular weight comes as raw Daltons -- convert to kDa for display
        mol_weight_da = result.get("sequence", {}).get("molWeight")
        molecular_weight = f"{mol_weight_da / 1000:.1f} kDa" if mol_weight_da else "Unknown"

        # Function description lives inside "comments" with type FUNCTION
        function_text = "No function description available."
        for comment in result.get("comments", []):
            if comment.get("commentType") == "FUNCTION":
                texts = comment.get("texts", [])
                if texts:
                    function_text = texts[0].get("value", function_text)
                break

        entries.append({
            "accession": accession,
            "protein_name": protein_name,
            "gene_name": gene_name,
            "organism": organism,
            "length": length,
            "molecular_weight": molecular_weight,
            "function": function_text,
            "url": f"https://www.uniprot.org/uniprotkb/{accession}/entry" if accession else "",
        })

    return entries

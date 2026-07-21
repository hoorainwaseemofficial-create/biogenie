"""
PubMed search service.
Uses NCBI's free E-utilities API (no API key required for light use).
Docs: https://www.ncbi.nlm.nih.gov/books/NBK25501/
"""

from Bio import Entrez
import re

# NCBI asks that you identify yourself with an email address.
# This isn't a secret key -- it's just used if NCBI needs to contact you
# about unusual usage. Replace with your own email.
Entrez.email = "your.email@example.com"


def search_pubmed(query: str, max_results: int = 5) -> list[dict]:
    """
    Search PubMed for a query (e.g. a protein or gene name) and return
    a list of papers with title, abstract, authors, journal, and PMID.
    """
    # Step 1: search for matching paper IDs
    search_handle = Entrez.esearch(db="pubmed", term=query, retmax=max_results)
    search_results = Entrez.read(search_handle)
    search_handle.close()

    id_list = search_results.get("IdList", [])
    if not id_list:
        return []

    # Step 2: fetch full details for those IDs
    fetch_handle = Entrez.efetch(
        db="pubmed", id=id_list, rettype="abstract", retmode="xml"
    )
    records = Entrez.read(fetch_handle)
    fetch_handle.close()

    papers = []
    for article in records.get("PubmedArticle", []):
        try:
            medline = article["MedlineCitation"]
            article_data = medline["Article"]

            title = str(article_data.get("ArticleTitle", "No title"))

            # Abstract can be split into multiple sections
            abstract_parts = article_data.get("Abstract", {}).get("AbstractText", [])
            abstract = " ".join(str(part) for part in abstract_parts) or "No abstract available."

            journal = str(article_data.get("Journal", {}).get("Title", "Unknown journal"))

            # Extract the real publication year from structured PubMed data,
            # instead of guessing from free text
            year = ""
            pub_date = (
                article_data.get("Journal", {})
                .get("JournalIssue", {})
                .get("PubDate", {})
            )
            if "Year" in pub_date:
                year = str(pub_date["Year"])
            elif "MedlineDate" in pub_date:
                # MedlineDate is a free-text fallback like "2021 Jan-Feb"
                # -- pull just the leading 4-digit year out of it
                match = re.search(r"(19|20)\d{2}", str(pub_date["MedlineDate"]))
                if match:
                    year = match.group(0)

            authors_list = article_data.get("AuthorList", [])
            authors = ", ".join(
                f"{a.get('ForeName', '')} {a.get('LastName', '')}".strip()
                for a in authors_list
                if "LastName" in a
            ) or "Unknown authors"

            pmid = str(medline.get("PMID", ""))

            papers.append({
                "title": title,
                "abstract": abstract,
                "journal": journal,
                "year": year,
                "authors": authors,
                "pmid": pmid,
                "url": f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/" if pmid else "",
            })
        except (KeyError, IndexError):
            # Skip any malformed record rather than crashing the whole search
            continue

    return papers

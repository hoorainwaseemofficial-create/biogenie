"""
Standalone test to check if PubMed search works at all, independent
of the Streamlit app. Run this directly:

    python test_pubmed.py
"""

from Bio import Entrez

Entrez.email = "hoorainwaseem.official@gmail.com"# match whatever you set in services/pubmed.py

print("Searching PubMed for 'insulin'...")
handle = Entrez.esearch(db="pubmed", term="insulin", retmax=5)
results = Entrez.read(handle)
handle.close()

print("Raw result:", results)
print("Number of IDs found:", len(results.get("IdList", [])))

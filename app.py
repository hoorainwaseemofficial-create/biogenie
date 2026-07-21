"""
BioGenie -- Phase 4 (complete core pipeline)
A research assistant for biology: search PubMed, UniProt, and PDB for
a protein/gene, save the results as "memory" in Pinecone, then ask
questions about it and get answers grounded in that real data (RAG).
"""

import re
import html
import streamlit as st

import config
from services.pubmed import search_pubmed
from services.uniprot import search_uniprot
from services.pdb import search_pdb
from services.vectorstore import save_documents, search_documents, get_memory_stats
from services.qa import answer_question

st.set_page_config(page_title="BioGenie", page_icon="🧬", layout="wide", initial_sidebar_state="expanded")

# ===========================================================
# THEME -- custom CSS to match the target design (dark sidebar,
# indigo/purple accent, light dashboard-style main area)
# ===========================================================
st.markdown("""
<style>
    :root {
        --accent: #6C63FF;
        --accent-2: #4C4FE8;
        --bg-main: #F7F8FC;
        --card-border: #E7E9F3;
    }
    .stApp { background: var(--bg-main); }

    /* Sidebar */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #14152B 0%, #0E0F1F 100%);
    }
    section[data-testid="stSidebar"] * { color: #E7E8F5 !important; }
    section[data-testid="stSidebar"] input,
    section[data-testid="stSidebar"] textarea {
        background: #1E2038 !important;
        border: 1px solid #2C2E4C !important;
        border-radius: 8px !important;
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
        caret-color: #FFFFFF !important;
    }
    section[data-testid="stSidebar"] input:focus,
    section[data-testid="stSidebar"] textarea:focus {
        border: 1px solid var(--accent) !important;
        box-shadow: 0 0 0 1px var(--accent) !important;
        outline: none !important;
    }
    section[data-testid="stSidebar"] input::placeholder,
    section[data-testid="stSidebar"] textarea::placeholder {
        color: #6B6E94 !important;
        -webkit-text-fill-color: #6B6E94 !important;
        opacity: 1 !important;
    }
    /* Override browser autofill highlighting (Edge/Chrome show their own
       color on fields they think are autofill-able, ignoring normal CSS) */
    section[data-testid="stSidebar"] input:-webkit-autofill,
    section[data-testid="stSidebar"] input:-webkit-autofill:hover,
    section[data-testid="stSidebar"] input:-webkit-autofill:focus,
    section[data-testid="stSidebar"] input:-webkit-autofill:active {
        -webkit-box-shadow: 0 0 0 1000px #1E2038 inset !important;
        box-shadow: 0 0 0 1000px #1E2038 inset !important;
        -webkit-text-fill-color: #FFFFFF !important;
        caret-color: #FFFFFF !important;
        border: 1px solid #2C2E4C !important;
        transition: background-color 9999s ease-in-out 0s;
    }
    section[data-testid="stSidebar"] .stButton button {
        background: linear-gradient(100deg, var(--accent), var(--accent-2));
        color: #fff !important;
        border: none;
        border-radius: 8px;
        font-weight: 600;
    }
    section[data-testid="stSidebar"] .stFileUploader section {
        background: #1A1B33 !important;
        border: 1px dashed #34365A !important;
        border-radius: 10px !important;
    }
    section[data-testid="stSidebar"] .stFileUploader section * {
        color: #C7C9E6 !important;
    }
    section[data-testid="stSidebar"] .stFileUploader button {
        background: #2A2C4E !important;
        color: #fff !important;
        border: 1px solid #3A3C60 !important;
    }
    section[data-testid="stSidebar"] .stFileUploader small {
        color: #8A8DB8 !important;
    }

    /* Section labels in sidebar */
    .sidebar-label {
        font-size: 11px;
        letter-spacing: 0.12em;
        color: #8A8DB8 !important;
        font-weight: 700;
        margin: 18px 0 8px;
    }

    /* Badges */
    .badge {
        display: inline-block;
        background: #EDEBFF;
        color: var(--accent-2);
        font-size: 12px;
        font-weight: 600;
        padding: 3px 10px;
        border-radius: 999px;
    }
    .badge-green {
        background: #E4F7EC; color: #1C9A5B;
    }

    /* Cards */
    .bio-card {
        background: #fff;
        border: 1px solid #E2E4F0;
        border-radius: 14px;
        padding: 20px 22px;
        margin-bottom: 16px;
        box-shadow: 0 2px 10px rgba(30,34,90,0.06);
    }
    .bio-card h3 {
        margin: 0 0 14px 0;
        font-size: 17px;
        display: flex; align-items: center; justify-content: space-between;
    }
    /* Style Streamlit's real bordered containers to match our card design */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        border: 1px solid #E2E4F0 !important;
        border-radius: 14px !important;
        box-shadow: 0 2px 10px rgba(30,34,90,0.06) !important;
        margin-bottom: 16px;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] > div { padding: 4px 4px; }

    .scroll-list {
        max-height: 480px;
        overflow-y: auto;
        padding-right: 6px;
    }
    .scroll-list::-webkit-scrollbar { width: 7px; }
    .scroll-list::-webkit-scrollbar-track { background: #F5F6FA; border-radius: 8px; }
    .scroll-list::-webkit-scrollbar-thumb { background: #C9CBE8; border-radius: 8px; }
    .scroll-list::-webkit-scrollbar-thumb:hover { background: var(--accent); }

    /* Paper row */
    .paper-row { display: flex; gap: 12px; padding: 12px 0; border-bottom: 1px solid #F0F1F8; }
    .paper-row:last-child { border-bottom: none; }
    .paper-num {
        flex-shrink: 0; width: 26px; height: 26px; border-radius: 50%;
        background: #EDEBFF; color: var(--accent-2); font-weight: 700; font-size: 12px;
        display: flex; align-items: center; justify-content: center;
    }
    .paper-title { font-weight: 600; font-size: 14.5px; color: #171923; margin-bottom: 2px; }
    .paper-title-link {
        font-weight: 700; font-size: 14.5px; color: #171923 !important;
        text-decoration: none; line-height: 1.4;
    }
    .paper-title-link:hover { color: var(--accent-2) !important; text-decoration: underline; }
    .paper-meta { font-size: 12.5px; color: #8A8DA6; margin-bottom: 6px; }
    .paper-meta-link {
        font-size: 12.5px; color: #8A8DA6 !important; text-decoration: none; margin-bottom: 6px; display: inline-block;
    }
    .paper-meta-link:hover { color: var(--accent-2) !important; text-decoration: underline; }
    .paper-abstract { font-size: 13.5px; color: #4B4F6B; line-height: 1.55; }
    .year-badge {
        flex-shrink: 0; align-self: flex-start; background: var(--accent); color: #fff !important;
        font-size: 12.5px; font-weight: 800; padding: 4px 12px; border-radius: 999px;
        box-shadow: 0 2px 6px rgba(108,99,255,0.35);
    }

    /* Info table (UniProt) -- proper bordered grid */
    .info-table { width: 100%; border-collapse: collapse; border: 1px solid var(--card-border); border-radius: 8px; overflow: hidden; }
    .info-table tr { border-bottom: 1px solid var(--card-border); }
    .info-table tr:last-child { border-bottom: none; }
    .info-table td { padding: 11px 12px; font-size: 13.5px; vertical-align: top; border-right: 1px solid var(--card-border); }
    .info-table td:last-child { border-right: none; }
    .info-table td:first-child { color: #8A8DA6; font-weight: 600; width: 38%; background: #FAFAFD; }
    .info-table td:last-child { color: #171923; }

    /* PDB structure table -- proper bordered grid */
    .pdb-table { width: 100%; border-collapse: collapse; border: 1px solid var(--card-border); border-radius: 8px; overflow: hidden; }
    .pdb-table th {
        text-align: left; font-size: 11.5px; color: #8A8DA6; padding: 9px 10px;
        border-bottom: 1px solid var(--card-border); background: #FAFAFD; font-weight: 700;
    }
    .pdb-table td { padding: 9px 10px; font-size: 13px; border-bottom: 1px solid var(--card-border); border-right: 1px solid #F5F6FA; }
    .pdb-table td:last-child { border-right: none; }
    .pdb-table tr:last-child td { border-bottom: none; }
    .pdb-id { color: var(--accent-2); font-weight: 700; }

    /* Ask panel -- flexbox based, reliable alignment */
    .chat-row { display: flex; margin-bottom: 12px; }
    .chat-row.user { justify-content: flex-end; }
    .chat-user {
        background: linear-gradient(100deg, var(--accent), var(--accent-2));
        color: #fff !important; padding: 10px 16px; border-radius: 14px 14px 2px 14px;
        max-width: 85%; font-size: 14px; line-height: 1.5;
    }
    .chat-user * { color: #fff !important; }
    .chat-answer {
        background: #F7F7FC; border: 1px solid var(--card-border); border-radius: 14px 14px 14px 2px;
        padding: 14px 16px; font-size: 14px; color: #262838; line-height: 1.65; white-space: pre-wrap;
    }
    .source-chip {
        display: inline-block; background: #EDEBFF; color: var(--accent-2);
        font-size: 11.5px; font-weight: 600; padding: 3px 9px; border-radius: 999px; margin: 4px 4px 0 0;
    }

    /* Header */
    .bio-header { display: flex; align-items: center; gap: 12px; margin-bottom: 4px; }
    .bio-header h1 {
        font-size: 26px; margin: 0;
        background: linear-gradient(100deg, var(--accent), #A78BFA);
        -webkit-background-clip: text; background-clip: text; color: transparent;
    }

    /* Top nav bar (quick-jump to each results section) */
    .top-nav {
        display: flex; gap: 28px; border-bottom: 2px solid #E2E4F0;
        margin: 18px 0 24px; padding-bottom: 0;
    }
    .top-nav a {
        display: flex; align-items: center; gap: 7px;
        font-size: 14.5px; font-weight: 600; color: #8A8DA6 !important;
        text-decoration: none; padding-bottom: 12px; margin-bottom: -2px;
        border-bottom: 3px solid transparent;
    }
    .top-nav a:hover { color: #4B4F6B !important; }
    .top-nav a.active { color: var(--accent-2) !important; border-bottom: 3px solid var(--accent); }
</style>
""", unsafe_allow_html=True)


def esc(text: str) -> str:
    """Escapes text for safe HTML embedding."""
    return html.escape(str(text)) if text else ""


def logo_svg(size: int = 40) -> str:
    """Returns an inline SVG DNA-helix logo badge (gradient rounded square)."""
    return f"""
    <svg width="{size}" height="{size}" viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg">
      <defs>
        <linearGradient id="logoGrad" x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" stop-color="#8B7CFF"/>
          <stop offset="100%" stop-color="#4C4FE8"/>
        </linearGradient>
      </defs>
      <rect width="40" height="40" rx="11" fill="url(#logoGrad)"/>
      <path d="M13 10c3 3 3 6 0 9m14-9c-3 3-3 6 0 9M13 21c3 3 3 6 0 9m14-9c-3 3-3 6 0 9"
            stroke="#fff" stroke-width="1.8" stroke-linecap="round" fill="none" opacity="0.95"/>
      <line x1="14" y1="14.5" x2="26" y2="14.5" stroke="#fff" stroke-width="1.6" stroke-linecap="round" opacity="0.85"/>
      <line x1="14" y1="25.5" x2="26" y2="25.5" stroke="#fff" stroke-width="1.6" stroke-linecap="round" opacity="0.85"/>
      <circle cx="13" cy="10" r="1.8" fill="#fff"/>
      <circle cx="27" cy="10" r="1.8" fill="#fff"/>
      <circle cx="13" cy="30" r="1.8" fill="#fff"/>
      <circle cx="27" cy="30" r="1.8" fill="#fff"/>
    </svg>
    """


# ---------------------------------------------------------
# Check API keys are configured before doing anything else
# ---------------------------------------------------------
missing_keys = config.check_keys()
if missing_keys:
    st.error(
        f"Missing API key(s): {', '.join(missing_keys)}. "
        "Copy `.env.example` to `.env` and paste your keys in, then restart the app."
    )
    st.stop()

# ---------------------------------------------------------
# Session state
# ---------------------------------------------------------
for key, default in [
    ("papers", []), ("entries", []), ("structures", []),
    ("last_query", ""), ("memory_namespace", ""),
]:
    if key not in st.session_state:
        st.session_state[key] = default

# ===========================================================
# SIDEBAR
# ===========================================================
with st.sidebar:
    st.markdown(
        f"<div style='display:flex;align-items:center;gap:10px;'>"
        f"{logo_svg(40)}"
        f"<div><div style='font-size:20px;font-weight:800;background:linear-gradient(100deg,#8B7CFF,#4C4FE8);"
        f"-webkit-background-clip:text;background-clip:text;color:transparent;'>BioGenie</div>"
        f"<div style='font-size:12px;color:#8A8DB8;'>Your AI Research Assistant</div></div></div>",
        unsafe_allow_html=True,
    )

    st.markdown("<div class='sidebar-label'>SEARCH</div>", unsafe_allow_html=True)
    protein_name = st.text_input("Protein or gene name", placeholder="e.g. BRCA1", label_visibility="collapsed")
    gene_id = st.text_input("Gene ID (optional)", placeholder="Gene ID (optional)", label_visibility="collapsed")
    search_clicked = st.button("🔍 Search", type="primary", use_container_width=True)

    st.markdown("<div class='sidebar-label'>UPLOAD FILES</div>", unsafe_allow_html=True)
    fasta_file = st.file_uploader("FASTA file", type=["fasta", "fa", "txt"], label_visibility="collapsed")
    if fasta_file is not None:
        st.markdown(
            f"<div style='background:#1A1B33;border:1px solid #2C2E4C;border-radius:8px;padding:8px 12px;"
            f"font-size:12.5px;margin-bottom:8px;'>✅ {esc(fasta_file.name)} ({fasta_file.size/1024:.1f} KB)</div>",
            unsafe_allow_html=True,
        )
    pdf_file = st.file_uploader("PDF paper", type=["pdf"], label_visibility="collapsed")
    if pdf_file is not None:
        st.markdown(
            f"<div style='background:#1A1B33;border:1px solid #2C2E4C;border-radius:8px;padding:8px 12px;"
            f"font-size:12.5px;margin-bottom:8px;'>✅ {esc(pdf_file.name)} ({pdf_file.size/1024:.1f} KB)</div>",
            unsafe_allow_html=True,
        )

# ---------------------------------------------------------
# Run search (logic runs before the rest of the sidebar draws,
# so "Save to Memory" / "Memory Status" are never stale)
# ---------------------------------------------------------
if search_clicked:
    query = protein_name.strip() or gene_id.strip()
    if not query:
        st.sidebar.warning("Enter a protein name or gene ID to search.")
    else:
        st.session_state.last_query = query
        with st.spinner(f"Searching PubMed, UniProt, and PDB for '{query}'..."):
            try:
                st.session_state.papers = search_pubmed(query, max_results=8)
            except Exception as e:
                st.error(f"PubMed search failed: {e}")
                st.session_state.papers = []
            try:
                st.session_state.entries = search_uniprot(query, max_results=1)
            except Exception as e:
                st.error(f"UniProt search failed: {e}")
                st.session_state.entries = []
            try:
                st.session_state.structures = search_pdb(query, max_results=5)
            except Exception as e:
                st.error(f"PDB search failed: {e}")
                st.session_state.structures = []

has_results = bool(
    st.session_state.papers or st.session_state.entries or st.session_state.structures
)

with st.sidebar:
    st.markdown("<div class='sidebar-label'>SAVE TO MEMORY</div>", unsafe_allow_html=True)
    st.caption("Save search results to your vector memory in Pinecone.")
    if has_results:
        if st.button("💾  Save to Memory", use_container_width=True):
            namespace = re.sub(r"[^a-z0-9]+", "-", st.session_state.last_query.lower()).strip("-")
            documents = []
            for paper in st.session_state.papers:
                documents.append({
                    "id": f"pubmed-{paper['pmid']}", "text": f"{paper['title']}. {paper['abstract']}",
                    "source": "pubmed", "title": paper["title"], "url": paper["url"],
                })
            for entry in st.session_state.entries:
                documents.append({
                    "id": f"uniprot-{entry['accession']}",
                    "text": f"{entry['protein_name']} ({entry['gene_name']}, {entry['organism']}): {entry['function']}",
                    "source": "uniprot", "title": entry["protein_name"], "url": entry["url"],
                })
            for structure in st.session_state.structures:
                documents.append({
                    "id": f"pdb-{structure['pdb_id']}",
                    "text": f"{structure['pdb_id']}: {structure['title']} (Method: {structure['method']}, Resolution: {structure['resolution']}, Released: {structure.get('released', 'N/A')})",
                    "source": "pdb", "title": structure["title"], "url": structure["url"],
                })
            with st.spinner(f"Saving {len(documents)} documents..."):
                try:
                    saved = save_documents(documents, namespace=namespace)
                    st.session_state.memory_namespace = namespace
                    st.success(f"Saved {saved} documents.")
                except Exception as e:
                    st.error(f"Failed to save: {e}")
    else:
        st.button("💾  Save to Memory", use_container_width=True, disabled=True)

    st.markdown("<div class='sidebar-label'>MEMORY STATUS</div>", unsafe_allow_html=True)
    stats = get_memory_stats()
    dot = "🟢" if stats["connected"] else "🔴"
    status_text = "Connected" if stats["connected"] else "Disconnected"
    st.markdown(
        f"<div style='background:#1A1B33;border:1px solid #2C2E4C;border-radius:10px;padding:12px 14px;'>"
        f"<div style='font-weight:700;font-size:13.5px;'>{dot} {status_text}</div>"
        f"<div style='font-size:11px;color:#8A8DB8;margin-top:10px;'>Pinecone Index</div>"
        f"<div style='font-size:13px;font-weight:600;'>{esc(stats['index_name'])}</div>"
        f"<div style='font-size:11px;color:#8A8DB8;margin-top:10px;'>Total Records</div>"
        f"<div style='font-size:13px;font-weight:600;'>{stats['total_records']}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )

    st.markdown(
        "<div style='margin-top:24px;font-size:11px;color:#5C5F80;'>🔒 Secure · Keys stored in .env</div>",
        unsafe_allow_html=True,
    )

# ===========================================================
# MAIN DASHBOARD
# ===========================================================
st.markdown(
    f"<div style='border-bottom:1px solid #E2E4F0;padding-bottom:18px;margin-bottom:20px;'>"
    f"<div class='bio-header'>{logo_svg(44)}<h1 style='margin-left:2px;'>BioGenie</h1></div>"
    "<p style='color:#8A8DA6;margin:2px 0 0 4px;'>Your AI research assistant for biology</p>"
    "</div>",
    unsafe_allow_html=True,
)

if not has_results:
    st.info("👈 Search for a protein or gene in the sidebar to get started.")
else:
    top_col1, top_col2 = st.columns([5, 1])
    with top_col1:
        st.markdown(
            f"<h3 style='margin-top:-8px;'>Results for '{esc(st.session_state.last_query)}'</h3>",
            unsafe_allow_html=True,
        )
    with top_col2:
        if st.button("🗑️ Clear Results", use_container_width=True):
            st.session_state.papers = []
            st.session_state.entries = []
            st.session_state.structures = []
            st.rerun()

    st.markdown(
        "<div class='top-nav'>"
        "<a href='#papers-section' class='active'>📄 Papers</a>"
        "<a href='#protein-section'>🧬 Protein Info</a>"
        "<a href='#structures-section'>📦 Structures</a>"
        "<a href='#ask-section'>💬 Ask BioGenie</a>"
        "</div>",
        unsafe_allow_html=True,
    )

    left_col, right_col = st.columns([1.6, 1])

    # ---------------- LEFT COLUMN ----------------
    with left_col:
        # Papers card
        papers = st.session_state.papers
        st.markdown("<span id='papers-section'></span>", unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown(
                f"<h3>📄 PubMed Papers <span class='badge'>{len(papers)} results</span></h3>",
                unsafe_allow_html=True,
            )
            if not papers:
                st.caption("No papers found.")
            else:
                rows = ""
                for i, paper in enumerate(papers, start=1):
                    year_html = f"<span class='year-badge'>{esc(paper['year'])}</span>" if paper.get("year") else ""
                    abstract_preview = paper["abstract"][:320] + ("..." if len(paper["abstract"]) > 320 else "")
                    url = esc(paper.get("url", ""))

                    title_html = (
                        f"<a href='{url}' target='_blank' class='paper-title-link'>{esc(paper['title'])}</a>"
                        if url else f"<span class='paper-title-link'>{esc(paper['title'])}</span>"
                    )
                    meta_html = (
                        f"<a href='{url}' target='_blank' class='paper-meta-link'>"
                        f"{esc(paper['authors'][:60])} · {esc(paper['journal'])}</a>"
                        if url else f"{esc(paper['authors'][:60])} · {esc(paper['journal'])}"
                    )

                    rows += (
                        f"<div class='paper-row'>"
                        f"<div class='paper-num'>{i}</div>"
                        f"<div style='flex:1;min-width:0;'>"
                        f"<div style='display:flex;justify-content:space-between;align-items:flex-start;gap:10px;'>"
                        f"<div class='paper-title'>{title_html}</div>{year_html}"
                        f"</div>"
                        f"<div class='paper-meta'>{meta_html}</div>"
                        f"<div class='paper-abstract'>{esc(abstract_preview)}</div>"
                        f"</div></div>"
                    )
                st.markdown(f"<div class='scroll-list'>{rows}</div>", unsafe_allow_html=True)
                if papers and papers[0].get("url"):
                    st.link_button("View all papers on PubMed →", papers[0]["url"], use_container_width=True)

        # PDB Structures card
        structures = st.session_state.structures
        st.markdown("<span id='structures-section'></span>", unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown(
                f"<h3>🧩 PDB Structures <span class='badge'>{len(structures)} structures</span></h3>",
                unsafe_allow_html=True,
            )
            if not structures:
                st.caption("No structures found.")
            else:
                table_rows = ""
                for s in structures:
                    table_rows += (
                        f"<tr><td class='pdb-id'>{esc(s['pdb_id'])}</td>"
                        f"<td>{esc(s['resolution'])}</td>"
                        f"<td>{esc(s['method'])}</td>"
                        f"<td>{esc(s.get('released', 'N/A'))}</td>"
                        f"<td><a href='{esc(s['url'])}' target='_blank'>View →</a></td></tr>"
                    )
                st.markdown(
                    f"<div class='scroll-list'><table class='pdb-table'><tr><th>PDB ID</th><th>Resolution</th>"
                    f"<th>Method</th><th>Released</th><th></th></tr>{table_rows}</table></div>",
                    unsafe_allow_html=True,
                )
                if structures and structures[0].get("url"):
                    st.link_button("View all structures on RCSB PDB →", structures[0]["url"], use_container_width=True)

    # ---------------- RIGHT COLUMN ----------------
    with right_col:
        # UniProt card
        entries = st.session_state.entries
        st.markdown("<span id='protein-section'></span>", unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown(
                "<h3>🧬 UniProt Protein Information <span class='badge badge-green'>Reviewed</span></h3>",
                unsafe_allow_html=True,
            )
            if not entries:
                st.caption("No protein entries found.")
            else:
                e = entries[0]
                info_rows = (
                    f"<tr><td>Protein Name</td><td>{esc(e['protein_name'])}</td></tr>"
                    f"<tr><td>Gene Name</td><td>{esc(e['gene_name'])}</td></tr>"
                    f"<tr><td>Organism</td><td>{esc(e['organism'])}</td></tr>"
                    f"<tr><td>UniProt ID</td><td>{esc(e['accession'])}</td></tr>"
                    f"<tr><td>Function</td><td>{esc(e['function'][:220])}</td></tr>"
                    f"<tr><td>Sequence Length</td><td>{esc(e['length'])} amino acids</td></tr>"
                    f"<tr><td>Molecular Weight</td><td>{esc(e['molecular_weight'])}</td></tr>"
                )
                st.markdown(f"<table class='info-table'>{info_rows}</table>", unsafe_allow_html=True)
                if e.get("url"):
                    st.link_button("View on UniProt →", e["url"], use_container_width=True)

        # Ask BioGenie card
        st.markdown("<span id='ask-section'></span>", unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown(
                "<h3>💬 Ask BioGenie "
                "<span class='badge badge-green'>Powered by Llama 3.3 70B (via Groq)</span></h3>",
                unsafe_allow_html=True,
            )
            if not st.session_state.memory_namespace:
                st.caption("Click 'Save to Memory' first, then ask a question here.")
            else:
                ask_input_col, ask_btn_col = st.columns([5, 1])
                with ask_input_col:
                    question = st.text_input(
                        "Ask a question about your saved data...", label_visibility="collapsed",
                        placeholder="Ask a question about your saved data...", key="ask_question_input",
                    )
                with ask_btn_col:
                    ask_clicked = st.button("Send ➤", use_container_width=True)

                if ask_clicked and question.strip():
                    st.markdown(
                        f"<div class='chat-row user'><div class='chat-user'>{esc(question)}</div></div>",
                        unsafe_allow_html=True,
                    )
                    with st.spinner("Thinking..."):
                        try:
                            context_docs = search_documents(
                                question, namespace=st.session_state.memory_namespace, top_k=5
                            )
                            answer = answer_question(question, context_docs)
                        except Exception as e:
                            st.error(f"Something went wrong: {e}")
                            context_docs, answer = [], None

                    if answer:
                        st.markdown(
                            f"<div class='chat-row'><div class='chat-answer'>{esc(answer)}</div></div>",
                            unsafe_allow_html=True,
                        )
                        if context_docs:
                            chips = "".join(
                                f"<span class='source-chip'>{i+1}. {esc(d['source'].upper())}</span>"
                                for i, d in enumerate(context_docs)
                            )
                            st.markdown(f"<div style='margin-top:2px;'>{chips}</div>", unsafe_allow_html=True)

# ---------------------------------------------------------
# Footer
# ---------------------------------------------------------
st.markdown(
    "<div style='text-align:center;color:#B5B8CC;font-size:12px;margin-top:30px;'>"
    "BioGenie v1.0.0 &nbsp;·&nbsp; Data from PubMed, UniProt &amp; PDB — Powered by Pinecone &amp; Groq"
    "<br>Built by Hoorain Waseem &nbsp;·&nbsp; hoorainwaseem.official@gmail.com</div>",
    unsafe_allow_html=True,
)

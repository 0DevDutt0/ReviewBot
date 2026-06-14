from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path

import streamlit as st

st.set_page_config(
    page_title="ReviewBot",
    page_icon="🤖",
    layout="wide",
)


def _run_async(coro):
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor() as pool:
                future = pool.submit(asyncio.run, coro)
                return future.result()
        return loop.run_until_complete(coro)
    except RuntimeError:
        return asyncio.run(coro)


def page_review_runner() -> None:
    st.title("ReviewBot — AI Code Review")
    st.markdown("Run an autonomous multi-model code review on any local codebase.")

    repo_path = st.text_input("Codebase path", placeholder="/path/to/your/project")
    pr_diff = st.text_area("PR Diff (optional)", height=150, placeholder="Paste diff here...")
    skip_educator = st.checkbox("Skip educator enrichment (faster)", value=False)

    if st.button("Run Review", type="primary"):
        if not repo_path:
            st.error("Please enter a codebase path.")
            return
        if not Path(repo_path).exists():
            st.error(f"Path does not exist: {repo_path}")
            return

        with st.spinner("Indexing and running AI agents..."):
            try:
                from reviewbot.indexer.codebase_indexer import CodebaseIndexer
                from reviewbot.review.pipeline import build_pipeline

                indexer = CodebaseIndexer()
                index = indexer.index(repo_path)

                pipeline = build_pipeline(skip_educator=skip_educator)
                initial_state = {
                    "repo_path": repo_path,
                    "pr_diff": pr_diff,
                    "codebase_index": index,
                    "review_id": "",
                    "architect_findings": [],
                    "quality_findings": [],
                    "performance_findings": [],
                    "test_findings": [],
                    "merged_findings": [],
                    "enriched_findings": [],
                    "review_summary": None,
                    "final_review_markdown": "",
                    "stage": "init",
                    "errors": [],
                }

                result = _run_async(pipeline.ainvoke(initial_state))
                st.session_state["last_result"] = result
            except Exception as e:
                st.error(f"Review failed: {e}")
                return

    if "last_result" in st.session_state:
        result = st.session_state["last_result"]
        summary = result.get("review_summary")
        markdown = result.get("final_review_markdown", "")

        if summary:
            col1, col2, col3 = st.columns(3)
            col1.metric("Total Findings", summary.total_findings)
            col2.metric("Recommendation", summary.recommendation)
            high_count = summary.by_severity.get("high", 0) + summary.by_severity.get("critical", 0)
            col3.metric("Critical/High", high_count)

        st.markdown("---")
        st.markdown(markdown)

        if markdown:
            st.download_button(
                "Download Report",
                data=markdown.encode(),
                file_name="reviewbot_report.md",
                mime="text/markdown",
            )


def page_codebase_explorer() -> None:
    st.title("Codebase Explorer")

    repo_path = st.text_input("Codebase path", key="explorer_path", placeholder="/path/to/project")

    if st.button("Analyse", key="analyse_btn"):
        if not repo_path or not Path(repo_path).exists():
            st.error("Invalid path.")
            return

        with st.spinner("Building dependency graph..."):
            try:
                from reviewbot.indexer.codebase_indexer import CodebaseIndexer

                indexer = CodebaseIndexer()
                index = indexer.index(repo_path)
                st.session_state["explorer_index"] = index
            except Exception as e:
                st.error(f"Failed: {e}")
                return

    if "explorer_index" not in st.session_state:
        return

    index = st.session_state["explorer_index"]

    col1, col2, col3 = st.columns(3)
    col1.metric("Files", len(index.files))
    col2.metric("Total Findings", index.total_findings)
    col3.metric("Circular Deps", len(index.circular_dependencies))

    if index.circular_dependencies:
        st.subheader("Circular Dependencies")
        for cycle in index.circular_dependencies[:10]:
            st.warning(" → ".join(cycle))

    st.subheader("Core Modules (by PageRank)")
    if index.core_modules:
        for i, mod in enumerate(index.core_modules[:10], 1):
            st.markdown(f"{i}. `{mod}`")

    nodes = index.dependency_graph.get("nodes", [])
    edges = index.dependency_graph.get("edges", [])
    if nodes and len(nodes) < 200:
        st.subheader("Dependency Graph")
        try:
            import streamlit.components.v1 as components
            from pyvis.network import Network

            net = Network(height="500px", width="100%", directed=True, bgcolor="#1e1e1e", font_color="white")
            net.set_options('{"physics": {"stabilization": {"iterations": 100}}}')

            for node in nodes[:100]:
                label = Path(str(node)).name if "/" in str(node) or "\\" in str(node) else str(node)
                net.add_node(str(node), label=label, title=str(node))

            for edge in edges[:300]:
                src = str(edge.get("source", edge[0] if isinstance(edge, (list, tuple)) else ""))
                dst = str(edge.get("target", edge[1] if isinstance(edge, (list, tuple)) else ""))
                if src in [str(n) for n in nodes[:100]] and dst in [str(n) for n in nodes[:100]]:
                    net.add_edge(src, dst)

            with tempfile.NamedTemporaryFile(suffix=".html", delete=False, mode="w") as f:
                net.save_graph(f.name)
                html = Path(f.name).read_text()

            components.html(html, height=520, scrolling=True)
        except Exception as e:
            st.info(f"Graph visualisation unavailable: {e}")
    elif nodes:
        st.info(f"Graph has {len(nodes)} nodes — too large to render. Showing top core modules above.")


def page_review_history() -> None:
    st.title("Review History")

    limit = st.slider("Show last N reviews", 5, 50, 20)

    if st.button("Refresh"):
        if "history" in st.session_state:
            del st.session_state["history"]

    if "history" not in st.session_state:
        try:
            from reviewbot.persistence.repository import list_reviews

            records = _run_async(list_reviews(limit=limit))
            st.session_state["history"] = records
        except Exception as e:
            st.error(f"Could not load history: {e}")
            return

    records = st.session_state.get("history", [])
    if not records:
        st.info("No reviews yet. Run a review first.")
        return

    for record in records:
        badge = {"APPROVE": "✅", "COMMENT": "💬", "REQUEST_CHANGES": "🚫"}.get(
            record.recommendation, "❓"
        )
        with st.expander(
            f"{badge} {record.recommendation} — `{record.repo_path}` — {record.created_at.strftime('%Y-%m-%d %H:%M')} — {record.total_findings} findings"
        ):
            st.markdown(record.executive_summary)
            if record.markdown_report:
                st.markdown(record.markdown_report[:5000])
                if len(record.markdown_report) > 5000:
                    st.info("(Report truncated — download for full version)")


pages = {
    "Review Runner": page_review_runner,
    "Codebase Explorer": page_codebase_explorer,
    "Review History": page_review_history,
}

selection = st.sidebar.radio("Navigation", list(pages.keys()))
pages[selection]()

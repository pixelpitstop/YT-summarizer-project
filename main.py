"""Main Streamlit application - YouTube Video Summarizer UI."""

from datetime import datetime

import streamlit as st

from modules.orchestrator import get_workflow
from utils.constants import APP_ICON, APP_TITLE, SUMMARY_LENGTHS
from utils.logger import get_logger

logger = get_logger("streamlit_ui")


def configure_page():
    """Configure Streamlit page settings."""
    st.set_page_config(
        page_title="MUN Prep Briefing",
        page_icon=APP_ICON,
        layout="wide",
        initial_sidebar_state="expanded",
    )

    st.markdown(
        """
        <style>
        :root {
            --ink: #102033;
            --muted: #5d6b7a;
            --paper: #f7f2ea;
            --panel: rgba(255, 255, 255, 0.84);
            --panel-strong: #ffffff;
            --accent: #8a4f2f;
            --accent-2: #243b53;
            --accent-3: #c57d3b;
            --border: rgba(16, 32, 51, 0.12);
            --shadow: 0 16px 40px rgba(16, 32, 51, 0.12);
        }

        .stApp {
            background:
                radial-gradient(circle at top left, rgba(197, 125, 59, 0.22), transparent 32%),
                radial-gradient(circle at top right, rgba(36, 59, 83, 0.14), transparent 28%),
                linear-gradient(180deg, #f6efe4 0%, #faf7f1 42%, #f5f1ea 100%);
            color: var(--ink);
        }

        .hero {
            background: linear-gradient(135deg, rgba(16, 32, 51, 0.96) 0%, rgba(36, 59, 83, 0.94) 60%, rgba(138, 79, 47, 0.96) 100%);
            color: #f8f4ef;
            padding: 2rem 2.1rem;
            border-radius: 28px;
            box-shadow: var(--shadow);
            border: 1px solid rgba(255, 255, 255, 0.12);
            margin-bottom: 1.5rem;
        }

        .hero h1 {
            margin: 0;
            font-size: 2.25rem;
            line-height: 1.05;
            letter-spacing: -0.03em;
        }

        .hero p {
            margin: 0.75rem 0 0;
            max-width: 58rem;
            color: rgba(248, 244, 239, 0.88);
            font-size: 1.02rem;
        }

        .hero-chip-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.65rem;
            margin-top: 1.15rem;
        }

        .hero-chip {
            padding: 0.45rem 0.8rem;
            border-radius: 999px;
            background: rgba(255, 255, 255, 0.13);
            border: 1px solid rgba(255, 255, 255, 0.16);
            font-size: 0.86rem;
            color: #fff8f1;
        }

        .section-card {
            background: var(--panel);
            border: 1px solid var(--border);
            border-radius: 24px;
            padding: 1.25rem 1.35rem;
            box-shadow: var(--shadow);
            backdrop-filter: blur(8px);
            margin-bottom: 1rem;
        }

        .section-title {
            color: var(--ink);
            margin: 0 0 0.6rem 0;
            font-weight: 700;
            letter-spacing: -0.02em;
        }

        .subtle-copy {
            color: var(--muted);
            line-height: 1.6;
        }

        .summary-box,
        .success-box,
        .error-box {
            border-radius: 18px;
            padding: 1rem 1.1rem;
            border: 1px solid var(--border);
            box-shadow: 0 8px 24px rgba(16, 32, 51, 0.06);
        }

        .summary-box {
            background: var(--panel-strong);
            border-left: 5px solid var(--accent);
        }

        .success-box {
            background: rgba(233, 247, 240, 0.92);
            color: #14532d;
            border-color: rgba(20, 83, 45, 0.16);
        }

        .error-box {
            background: rgba(254, 242, 242, 0.92);
            color: #7f1d1d;
            border-color: rgba(127, 29, 29, 0.18);
        }

        div[data-testid="stMetric"] {
            background: rgba(255, 255, 255, 0.72);
            border: 1px solid var(--border);
            border-radius: 18px;
            padding: 0.85rem 1rem;
            box-shadow: 0 10px 24px rgba(16, 32, 51, 0.05);
        }

        div[data-testid="stSidebar"] {
            background: linear-gradient(180deg, rgba(255, 255, 255, 0.96), rgba(248, 244, 237, 0.95));
            border-right: 1px solid rgba(16, 32, 51, 0.08);
        }

        .prep-banner {
            display: grid;
            grid-template-columns: repeat(3, minmax(0, 1fr));
            gap: 0.9rem;
            margin: 1rem 0 1.2rem;
        }

        .prep-tile {
            background: rgba(255, 255, 255, 0.78);
            border: 1px solid var(--border);
            border-radius: 20px;
            padding: 0.9rem 1rem;
        }

        .prep-tile strong {
            display: block;
            margin-bottom: 0.3rem;
            color: var(--ink);
        }

        .prep-tile span {
            color: var(--muted);
            font-size: 0.95rem;
        }

        @media (max-width: 900px) {
            .prep-banner {
                grid-template-columns: 1fr;
            }

            .hero h1 {
                font-size: 1.85rem;
            }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def display_header():
    """Display application header."""
    st.markdown(
        f"""
        <div class="hero">
            <h1>{APP_ICON} MUN Prep Briefing Room</h1>
            <p>
                Turn a YouTube talk, interview, or explainer into a clean delegate-ready brief.
                Use it to collect talking points, shape a position, and walk into committee with clarity.
            </p>
            <div class="hero-chip-row">
                <span class="hero-chip">Fast first-pass briefings</span>
                <span class="hero-chip">Long-form transcript available</span>
                <span class="hero-chip">Local summaries stored for revision</span>
                <span class="hero-chip">Built for prep, not clutter</span>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        """
        <div class="prep-banner">
            <div class="prep-tile"><strong>1. Pick a source</strong><span>Paste the video you want to distill into committee notes.</span></div>
            <div class="prep-tile"><strong>2. Choose the depth</strong><span>Short for a quick read, medium for prep, detailed for deep study.</span></div>
            <div class="prep-tile"><strong>3. Review the brief</strong><span>Use the transcript, summary, and history as a reusable prep folder.</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def display_main_section():
    """Display the main input and processing section."""
    st.markdown('<div class="section-card">', unsafe_allow_html=True)
    st.markdown('<h2 class="section-title">Create a delegate brief</h2>', unsafe_allow_html=True)
    st.markdown(
        '<p class="subtle-copy">Paste a YouTube link, choose how much detail you want, and let the app extract the key points you can use for MUN prep, speaking notes, or quick review.</p>',
        unsafe_allow_html=True,
    )

    col1, col2 = st.columns([3, 1])

    with col1:
        youtube_url = st.text_input(
            "Source video",
            placeholder="https://www.youtube.com/watch?v=...",
            help="Paste any YouTube video URL here",
        )

    with col2:
        summary_length = st.selectbox(
            "Brief depth",
            options=list(SUMMARY_LENGTHS.keys()),
            format_func=lambda value: {
                "short": "Quick brief",
                "medium": "Prep notes",
                "detailed": "Full dossier",
            }.get(value, value.capitalize()),
            help="Choose the level of detail for your prep",
        )

    st.caption("Tip: use quick brief for a first scan, then move to prep notes or full dossier if you need more speaking material.")

    if st.button("🗂️ Build briefing note", key="generate_btn", use_container_width=True):
        if not youtube_url:
            st.error("Please enter a YouTube URL.")
            st.markdown("</div>", unsafe_allow_html=True)
            return

        workflow = get_workflow()

        with st.spinner("Preparing your briefing note... this usually takes a few minutes."):
            logger.info(f"User initiated processing for: {youtube_url}")
            result = workflow.process_youtube_video(youtube_url, summary_length)

        if result["success"]:
            st.markdown(
                f'<div class="success-box">{result["message"]}</div>',
                unsafe_allow_html=True,
            )

            stats = workflow.get_stats()
            st.markdown("### Outcome at a glance")
            a, b, c = st.columns(3)
            with a:
                st.metric("Total summaries saved", stats.get("total_summaries", 0))
            with b:
                st.metric("Brief type", result["length_type"].capitalize())
            with c:
                transcript_words = len(result["transcript"].split())
                summary_words = len(result["summary"].split())
                compression = (1 - summary_words / transcript_words) * 100 if transcript_words else 0
                st.metric("Compression", f"{compression:.1f}%")

            left, right = st.columns([1.35, 1])
            with left:
                st.subheader("Video details")
                st.write(f"**Title:** {result['title']}")
                st.write(f"**Source:** {result['url']}")
                st.write(f"**Brief depth:** {result['length_type'].capitalize()}")
                st.write(f"**Saved at:** {datetime.now().strftime('%Y-%m-%d %H:%M')}")

            with right:
                st.subheader("Transcript + summary size")
                st.metric("Transcript length", f"{transcript_words} words")
                st.metric("Summary length", f"{summary_words} words")

            st.markdown("---")
            st.subheader("Your briefing note")
            st.markdown(f'<div class="summary-box">{result["summary"]}</div>', unsafe_allow_html=True)

            st.markdown("#### Full transcript")
            st.text_area(
                "Transcript",
                value=result["transcript"],
                height=240,
                disabled=True,
                label_visibility="collapsed",
            )

            st.code(result["summary"], language="text")

        else:
            st.markdown(
                f'<div class="error-box">{result.get("error", "Unknown error occurred")}</div>',
                unsafe_allow_html=True,
            )
            if result.get("message"):
                st.info(f"Details: {result['message']}")

    st.markdown("</div>", unsafe_allow_html=True)


def display_history_section():
    """Display summary history sidebar."""
    with st.sidebar:
        st.markdown("### Briefing archive")
        st.caption("A running record of previous summaries you can revisit while preparing.")

        workflow = get_workflow()
        summaries = workflow.get_summary_history(limit=20)

        if summaries:
            st.subheader(f"Recent briefs ({len(summaries)})")

            for summary in summaries:
                created_at = summary.get("created_at", "Unknown")
                title = summary.get("title", "Unknown Title")[:40]
                summary_id = summary.get("id")
                length_type = summary.get("length_type", "unknown")

                with st.expander(f"📎 {title}... ({length_type})", expanded=False):
                    st.write(f"**Created:** {created_at}")
                    st.write(f"**Type:** {length_type.capitalize()}")

                    summary_text = summary.get("summary", "")[:300]
                    st.write("**Preview:**")
                    st.write(summary_text + "...")

                    if st.button("View full brief", key=f"view_{summary_id}"):
                        full = workflow.get_summary_by_id(summary_id)
                        if full:
                            st.write(full["summary"])

        else:
            st.info("No briefs saved yet. Build one from a YouTube video to start your archive.")

        st.markdown("---")
        stats = workflow.get_stats()
        if stats:
            st.subheader("Archive stats")
            st.metric("Total summaries", stats.get("total_summaries", 0))
            oldest = stats.get("oldest_created")
            newest = stats.get("newest_created")
            if oldest:
                st.caption(f"Oldest: {oldest}")
            if newest:
                st.caption(f"Newest: {newest}")


def display_info_section():
    """Display information and help section."""
    st.markdown("---")

    left, right = st.columns(2)

    with left:
        st.subheader("What happens behind the scenes")
        st.markdown(
            """
            - The app pulls the audio from the YouTube video.
            - Whisper turns speech into a transcript.
            - Mistral turns that transcript into a concise brief.
            - Everything is saved locally so you can revisit it later.
            """
        )

    with right:
        st.subheader("Best use cases for MUN prep")
        st.markdown(
            """
            - Scan policy explainers before committee.
            - Pull out speaking points from long interviews.
            - Build background notes for a topic you are studying.
            - Save time when you need a clean first read, not a full research stack.
            """
        )

    st.markdown("---")

    with st.expander("Checklist before you start"):
        st.markdown(
            """
            Make sure you have:
            - Ollama running on your machine (`ollama serve`)
            - Mistral installed (`ollama pull mistral`)
            - FFmpeg installed for audio processing
            - At least 3-5 GB of free disk space
            """
        )


def main():
    """Main Streamlit application."""
    configure_page()

    display_header()
    display_main_section()
    display_history_section()
    display_info_section()


if __name__ == "__main__":
    main()

import streamlit as st


def apply_theme() -> None:
    st.markdown(
        """
        <style>
            body {
                color: #2D1B4E;
                background: linear-gradient(180deg, #f5f0ff, #ffffff);
            }
            @keyframes fadeIn {
                from { opacity: 0; }
                to { opacity: 1; }
            }
            @keyframes slideUp {
                from {
                    opacity: 0;
                    transform: translateY(20px);
                }
                to {
                    opacity: 1;
                    transform: translateY(0);
                }
            }
            .stApp {
                background: linear-gradient(155deg, #F7F3FF 0%, #F1E8FF 52%, #EAE0FF 100%);
                color: #1F1538;
            }
            .fade-in {
                animation: fadeIn 0.8s ease;
            }
            .slide-up {
                animation: slideUp 0.6s ease both;
            }
            .card {
                background: white;
                padding: 16px;
                border-radius: 16px;
                box-shadow: 0px 4px 12px rgba(0,0,0,0.08);
                margin-bottom: 16px;
                animation: slideUp 0.6s ease both;
                transition: transform 0.2s ease, box-shadow 0.2s ease;
            }
            .card:hover {
                transform: scale(1.02);
                box-shadow: 0px 8px 20px rgba(0,0,0,0.12);
            }
            .card:nth-child(1) { animation-delay: 0.1s; }
            .card:nth-child(2) { animation-delay: 0.2s; }
            .card:nth-child(3) { animation-delay: 0.3s; }
            .hero-alert {
                background: linear-gradient(90deg, #ff4d6d, #7b2cbf);
                padding: 20px;
                border-radius: 16px;
                color: white !important;
                font-size: 20px;
                font-weight: bold;
                box-shadow: 0 0 20px rgba(123,44,191,0.4);
                animation: pulse 2s infinite;
                margin-bottom: 0.9rem;
            }
            .food-card {
                background: white;
                padding: 15px;
                border-radius: 12px;
                margin: 10px 0;
                box-shadow: 0 4px 10px rgba(0,0,0,0.1);
            }
            .chat-user {
                background: #E6D9FF;
                padding: 10px;
                border-radius: 12px;
                text-align: right;
                margin: 5px;
                color: #2D1B4E !important;
            }
            .chat-ai {
                background: white;
                padding: 12px;
                border-radius: 12px;
                margin: 5px;
                box-shadow: 0 2px 8px rgba(0,0,0,0.1);
                color: #2D1B4E !important;
            }
            .score-card {
                background: linear-gradient(90deg, #7b2cbf, #9d4edd);
                color: white !important;
                padding: 20px;
                border-radius: 16px;
                text-align: center;
            }
            @keyframes pulse {
                0% { box-shadow: 0 0 10px rgba(255,0,0,0.3); }
                50% { box-shadow: 0 0 20px rgba(255,0,0,0.6); }
                100% { box-shadow: 0 0 10px rgba(255,0,0,0.3); }
            }
            .food-card:hover {
                transform: scale(1.02);
                transition: 0.3s;
            }
            .glass-card {
                background: #FFFFFF;
                border: 1px solid #e9ddff;
                border-radius: 1rem;
                padding: 1rem 1.15rem;
                margin-bottom: 1rem;
                box-shadow: 0 8px 24px rgba(91, 67, 140, 0.08);
                animation: slideUp 0.6s ease both;
                transition: transform 0.2s ease, box-shadow 0.2s ease;
            }
            .glass-card:hover {
                transform: scale(1.02);
                box-shadow: 0 14px 26px rgba(91, 67, 140, 0.14);
            }
            [data-testid="metric-container"] {
                animation: slideUp 0.6s ease both;
            }
            [data-testid="column"]:nth-child(1) [data-testid="metric-container"] { animation-delay: 0.1s; }
            [data-testid="column"]:nth-child(2) [data-testid="metric-container"] { animation-delay: 0.2s; }
            [data-testid="column"]:nth-child(3) [data-testid="metric-container"] { animation-delay: 0.3s; }
            .kpi {
                font-size: 1.45rem;
                font-weight: 700;
                color: #5d3aa0;
                margin-bottom: 0.3rem;
            }
            .soft-text {
                color: #6b5c90;
                font-size: 0.92rem;
                line-height: 1.5;
            }
            .risk-row {
                display:flex;
                justify-content:space-between;
                align-items:center;
                margin-bottom:12px;
                color:#3f3a5b;
                font-size:0.95rem;
            }
            [data-testid="stSidebar"] {
                background: linear-gradient(180deg, #EFE5FF 0%, #E7D6FF 100%);
                border-right: 1px solid #D8C2FF;
            }
            [data-testid="stSidebarNav"] {
                display: none !important;
            }
            [data-testid="stSidebarUserContent"] {
                padding-top: 0.75rem;
            }
            .sidebar-brand {
                display: flex;
                align-items: center;
                gap: 0.75rem;
                padding: 0.35rem 0 1rem 0;
                margin-bottom: 0.5rem;
                border-bottom: 1px solid #d8c0ff;
            }
            .sidebar-brand-icon {
                font-size: 1.75rem;
                line-height: 1;
                filter: drop-shadow(0 2px 8px rgba(124, 58, 237, 0.28));
            }
            .sidebar-brand-title {
                font-size: 1.15rem;
                font-weight: 700;
                color: #4c2d88;
                letter-spacing: 0.02em;
            }
            .sidebar-brand-tagline {
                font-size: 0.78rem;
                color: #6f5a9b;
                margin-top: 0.15rem;
            }
            .sidebar-nav-label {
                font-size: 0.72rem;
                text-transform: uppercase;
                letter-spacing: 0.12em;
                color: #5e4d88;
                margin: 0.25rem 0 0.65rem 0;
                font-weight: 600;
            }
            [data-testid="stSidebar"] .stRadio > div {
                display: flex;
                flex-direction: column;
                gap: 0.35rem;
            }
            [data-testid="stSidebar"] .stRadio > label {
                display: flex !important;
                align-items: center;
                margin: 0 !important;
                padding: 0.55rem 0.75rem !important;
                border-radius: 12px !important;
                border: 1px solid #d6bfff !important;
                background: rgba(255,255,255,0.66) !important;
                color: #4b3b73 !important;
                font-size: 0.92rem !important;
                font-weight: 600 !important;
                transition: all 0.3s ease;
            }
            [data-testid="stSidebar"] .stRadio > label:hover {
                background: rgba(196, 181, 253, 0.55) !important;
                border-color: #b995f8 !important;
                transform: translateX(3px);
            }
            [data-testid="stSidebar"] .stRadio > label:has(input:checked) {
                background: linear-gradient(110deg, #6D28D9, #9333EA) !important;
                border-color: #6D28D9 !important;
                box-shadow: 0 8px 18px rgba(109, 40, 217, 0.24);
                color: #ffffff !important;
            }
            .stProgress > div > div > div > div {
                background: linear-gradient(90deg, #6D28D9, #A855F7);
                transition: width 0.6s ease-in-out;
            }
            .status-pill {
                padding: 5px 12px;
                border-radius: 999px;
                display: inline-block;
                font-weight: 600;
            }
            .warning-pill {
                background: rgba(251, 191, 36, 0.12);
                border: 1px solid rgba(245, 158, 11, 0.3);
                border-radius: 12px;
                padding: 0.55rem 0.8rem;
                margin-bottom: 0.45rem;
                color: #8a5c00;
            }
            .path-tree {
                background: #ffffff;
                border: 1px solid #e9ddff;
                border-radius: 16px;
                padding: 1.1rem 1.25rem 0.75rem 1.25rem;
                margin-top: 0.75rem;
                font-size: 0.92rem;
                line-height: 1.45;
                box-shadow: 0 8px 24px rgba(91, 67, 140, 0.08);
            }
            .path-tree ul {
                list-style: none;
                margin: 0.35rem 0 0.5rem 0.6rem;
                padding-left: 0.85rem;
                border-left: 2px solid rgba(124, 58, 237, 0.35);
            }
            .path-root {
                border-left: none !important;
                padding-left: 0 !important;
                margin-left: 0 !important;
            }
            .path-branch-title {
                font-weight: 700;
                color: #5e41a6;
                font-size: 1rem;
            }
            .path-node--root {
                margin-bottom: 0.85rem;
            }
            .path-node--metric {
                color: #4f426f;
                font-size: 0.88rem;
            }
            .path-note {
                color: #77639e;
                font-size: 0.86rem;
                margin: 0.4rem 0 0.5rem 0;
            }
            .path-leaves {
                margin-top: 0.45rem !important;
                border-left-color: rgba(124, 58, 237, 0.25) !important;
            }
            .path-node--high { color: #dc2626; }
            .path-node--mod { color: #b45309; }
            .path-node--low { color: #15803d; }
            .path-leaf-title { font-weight: 600; }
            .path-leaf-detail { font-size: 0.82rem; opacity: 0.92; margin-top: 0.15rem; }
            .path-tag {
                font-size: 0.72rem;
                padding: 2px 8px;
                border-radius: 999px;
                margin-left: 0.35rem;
                vertical-align: middle;
            }
            .path-tag--modeled {
                background: rgba(124, 58, 237, 0.12);
                border: 1px solid rgba(124, 58, 237, 0.3);
                color: #5e41a6;
            }
            .path-tag--confirmed {
                background: rgba(244, 114, 182, 0.14);
                border: 1px solid rgba(244, 114, 182, 0.3);
                color: #9d2b72;
            }
            .path-footnote {
                font-size: 0.78rem;
                color: #7b679f;
                margin: 0.75rem 0 0 0;
            }
            button {
                transition: all 0.2s ease;
            }
            button:hover {
                transform: scale(1.05);
            }
            .stButton > button {
                border-radius: 999px !important;
                border: none !important;
                color: #ffffff !important;
                background: linear-gradient(90deg, #7C3AED, #9333EA) !important;
                font-weight: 600 !important;
                padding: 0.5rem 1.05rem !important;
                transition: transform 0.25s ease, box-shadow 0.25s ease, opacity 0.25s ease !important;
                box-shadow: 0 8px 20px rgba(109, 40, 217, 0.24);
            }
            .stButton > button:hover {
                transform: translateY(-1px) scale(1.02);
                box-shadow: 0 12px 24px rgba(109, 40, 217, 0.3);
                opacity: 0.96;
            }
            .stButton > button p, .stButton > button span {
                color: inherit !important;
            }
            .stDownloadButton > button {
                border-radius: 999px !important;
                border: 1px solid #cbb2fb !important;
                color: #5a3b99 !important;
                background: #ffffff !important;
                transition: all 0.3s ease !important;
            }
            .stDownloadButton > button:hover {
                border-color: #7C3AED !important;
                transform: scale(1.03);
            }
            .stFileUploader, .stDataFrame, .stExpander {
                background: #ffffff;
                border-radius: 1rem;
            }
            [data-testid="stImage"] img {
                animation: fadeIn 0.8s ease;
                transition: transform 0.25s ease, box-shadow 0.25s ease;
                border-radius: 12px;
            }
            [data-testid="stImage"] img:hover {
                transform: scale(1.015);
                box-shadow: 0 8px 20px rgba(0, 0, 0, 0.12);
            }
            .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4 {
                color: #2D1B4E;
                font-weight: 700;
                letter-spacing: 0.01em;
            }
            .stCaption, .stText, .stAlert {
                color: #4C3B73 !important;
            }
            [data-testid="stException"], [data-testid="stException"] * {
                color: #1F1538 !important;
            }
            p, label, span, .stMarkdown, .stMarkdown p, .stMarkdown span {
                color: #2D1B4E !important;
            }
            .stButton > button,
            .stButton > button p,
            .stButton > button span,
            [data-testid="stSidebar"] .stRadio > label:has(input:checked),
            [data-testid="stSidebar"] .stRadio > label:has(input:checked) p,
            [data-testid="stSidebar"] .stRadio > label:has(input:checked) span {
                color: #ffffff !important;
            }
            .stMetric label, .stMetric [data-testid="stMetricValue"] {
                color: #2D1B4E !important;
            }
            .skeleton-line {
                width: 100%;
                height: 0.8rem;
                border-radius: 999px;
                margin: 0.45rem 0;
                background: linear-gradient(90deg, #efe7ff 25%, #f7f2ff 50%, #efe7ff 75%);
                background-size: 300% 100%;
                animation: shimmer 1.2s infinite;
            }
            @keyframes shimmer {
                0% { background-position: 200% 0; }
                100% { background-position: -200% 0; }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_html(markup: str, target=None) -> None:
    """Render HTML via st.markdown without CommonMark indented-code-block artifacts."""
    cleaned = "\n".join(line.lstrip() for line in markup.strip().splitlines() if line.strip())
    (target if target is not None else st).markdown(cleaned, unsafe_allow_html=True)


def card(title: str, body: str) -> None:
    st.markdown(
        f"""
        <div class="glass-card">
            <div class="kpi">{title}</div>
            <div class="soft-text">{body}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

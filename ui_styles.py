import base64
from pathlib import Path

CUSTOM_CSS = """
<style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    .stDeployButton {display: none !important;}
    div[data-testid="stDecoration"] {visibility: hidden; height: 0px;}
    div[data-testid="stStatusWidget"] {visibility: hidden;}

    .hero-container {
        background: linear-gradient(135deg, #1E293B 0%, #0F172A 100%);
        border-radius: 14px;
        padding: 24px 28px;
        margin-bottom: 24px;
        color: #F8FAFC;
        box-shadow: 0 4px 16px rgba(0, 0, 0, 0.08);
    }
    .hero-brand {
        display: flex;
        align-items: center;
        gap: 18px;
    }
    .hero-logo {
        width: 78px;
        height: 78px;
        border-radius: 50%;
        object-fit: cover;
        background: #FFFFFF;
        padding: 3px;
        box-shadow: 0 4px 14px rgba(0, 0, 0, 0.25);
        flex-shrink: 0;
    }
    .hero-title {
        font-size: 2.1rem;
        font-weight: 800;
        margin-bottom: 4px;
        letter-spacing: -0.5px;
    }
    .hero-subtitle {
        color: #94A3B8;
        font-size: 0.95rem;
    }
    .metric-badge {
        background: rgba(255, 255, 255, 0.1);
        border: 1px solid rgba(255, 255, 255, 0.15);
        border-radius: 10px;
        padding: 10px 16px;
        text-align: center;
    }
    .metric-val {
        font-size: 1.4rem;
        font-weight: 700;
        color: #38BDF8;
    }
    .metric-lbl {
        font-size: 0.75rem;
        color: #CBD5E1;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    .card-badge {
        font-size: 0.75rem;
        font-weight: 700;
        padding: 3px 10px;
        border-radius: 9999px;
        display: inline-block;
        margin-right: 6px;
        margin-bottom: 6px;
    }
    .next-highlight {
        background: linear-gradient(135deg, #FFF7ED 0%, #FFEDD5 100%);
        border: 1px solid #FDBA74;
        border-radius: 12px;
        padding: 16px 20px;
        margin-bottom: 18px;
    }
</style>
"""


def get_logo_base64(logo_path: Path) -> str:
    if logo_path.exists():
        return base64.b64encode(logo_path.read_bytes()).decode("utf-8")
    return ""


def build_hero_html(logo_b64: str, upcoming_count: int, polls_count: int) -> str:
    logo_img_html = (
        f'<img src="data:image/png;base64,{logo_b64}" alt="Barra Ocean Runners Logo" class="hero-logo" />'
        if logo_b64
        else ""
    )
    return f"""
    <div class="hero-container">
        <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 16px;">
            <div class="hero-brand">
                {logo_img_html}
                <div>
                    <div class="hero-title">BARRA OCEAN RUNNERS</div>
                    <div class="hero-subtitle">Run Club na Praia da Barra, Aveiro • Sábados 9h00 & Domingos 10h00</div>
                    <div style="color: #CBD5E1; font-size: 0.85rem; margin-top: 4px;">
                        📍 Estacionamento à entrada da Praia da Barra &nbsp;|&nbsp; Corremos juntos, treinamos, participamos em provas e, acima de tudo, desfrutamos do caminho.
                    </div>
                </div>
            </div>
            <div style="display: flex; gap: 12px;">
                <div class="metric-badge">
                    <div class="metric-val">{upcoming_count}</div>
                    <div class="metric-lbl">Próximos Treinos</div>
                </div>
                <div class="metric-badge">
                    <div class="metric-val">{polls_count}</div>
                    <div class="metric-lbl">Votações</div>
                </div>
            </div>
        </div>
    </div>
    """

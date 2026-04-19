import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots

st.set_page_config(
    page_title="Simulation Patrimoniale",
    page_icon="📈",
    layout="wide"
)

# ── Style global ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .block-container { padding-top: 1.5rem; padding-bottom: 1rem; }
    .cf-block {
        background: #1e2030;
        border-radius: 10px;
        padding: 14px 18px;
        margin-bottom: 8px;
        border: 0.5px solid #2a2a3a;
        height: 100%;
    }
    .cf-title { font-size: 11px; font-weight: 600; text-transform: uppercase;
                letter-spacing: .05em; margin-bottom: 8px; }
    .cf-row { display: flex; justify-content: space-between; font-size: 12px;
              margin-bottom: 3px; color: #e2e8f0; }
    .cf-key { color: #94a3b8; }
    .cf-sep { border-top: 0.5px solid #2a2a3a; margin: 6px 0; }
    .cf-total { display: flex; justify-content: space-between;
                font-size: 13px; font-weight: 600; color: #e2e8f0; }
    .pos { color: #4ade80; font-weight: 600; }
    .neg { color: #f87171; font-weight: 600; }
    .neu { color: #e2e8f0; font-weight: 600; }
    .section-title {
        font-size: 12px; font-weight: 600; color: #64748b;
        text-transform: uppercase; letter-spacing: .07em;
        margin: 1.5rem 0 .4rem; border-bottom: 0.5px solid #2a2a3a;
        padding-bottom: 4px;
    }
</style>
""", unsafe_allow_html=True)

COL_A = "#3b82f6"
COL_B = "#f97316"
COL_C = "#22c55e"

# ─────────────────────────────────────────────────────────────────────────────
# FONCTIONS FINANCIÈRES
# ─────────────────────────────────────────────────────────────────────────────

def get_mensualite(principal, taux=0.035, duree=20):
    if principal <= 0:
        return 0.0
    r = taux / 12
    n = duree * 12
    return principal * r / (1 - (1 + r) ** -n)

def build_schedule(principal, taux=0.035, duree=20):
    if principal <= 0:
        return []
    r = taux / 12
    n = int(duree * 12)
    mens = get_mensualite(principal, taux, duree)
    cap = principal
    out = []
    for _ in range(n):
        interet = cap * r
        remb = min(mens - interet, cap)
        cap = max(0.0, cap - remb)
        out.append(cap)
    return out

def cap_restant(schedule, annees_owned):
    if not schedule or annees_owned <= 0:
        return schedule[0] if schedule else 0.0
    if annees_owned >= 20:
        return 0.0
    idx = min(annees_owned * 12 - 1, len(schedule) - 1)
    return schedule[idx]

def simulate(p):
    START, END = 25, 70
    sA = build_schedule(p["prix_a"] * 0.8)
    sB = build_schedule(p["prix_b"] * 0.8)
    sC = build_schedule(p["prix_c"] * 0.8)

    aRes, bRes, cRes = [], [], []
    bA = bB = bC = 0.0
    ivA = ivB = ivC = 0.0

    for y in range(END - START + 1):
        age = START + y
        rb = p["r_bourse"] / 100
        ri = p["r_immo"] / 100

        # A
        if age >= p["age_a"]:
            yo = age - p["age_a"]
            if yo == 0: ivA = p["prix_a"]
            ivA *= (1 + ri)
            eq = max(0.0, ivA - cap_restant(sA, yo + 1))
            bA = bA * (1 + rb) + p["ep_a"] * 12
        else:
            eq = 0.0
            bA = bA * (1 + rb) + p["ep_a"] * 12
        aRes.append({"age": age, "immo": round(eq), "bourse": round(bA), "net": round(eq + bA)})

        # B
        if age >= p["age_b"]:
            yo = age - p["age_b"]
            if yo == 0: ivB = p["prix_b"]
            ivB *= (1 + ri)
            eq = max(0.0, ivB - cap_restant(sB, yo + 1))
            bB = bB * (1 + rb) + p["ep_b"] * 12
        else:
            eq = 0.0
            bB = bB * (1 + rb) + p["ep_b"] * 12
        bRes.append({"age": age, "immo": round(eq), "bourse": round(bB), "net": round(eq + bB)})

        # C
        if age >= p["age_c"]:
            yo = age - p["age_c"]
            if yo == 0: ivC = p["prix_c"]
            ivC *= (1 + ri)
            eq = max(0.0, ivC - cap_restant(sC, yo + 1))
            bC = bC * (1 + rb) + p["ep_cpost"] * 12
        else:
            eq = 0.0
            bC = bC * (1 + rb) + p["ep_c"] * 12
        cRes.append({"age": age, "immo": round(eq), "bourse": round(bC), "net": round(eq + bC)})

    return pd.DataFrame(aRes), pd.DataFrame(bRes), pd.DataFrame(cRes)

def fmt(n):
    n = int(n)
    s = "-" if n < 0 else ""
    a = abs(n)
    if a >= 1_000_000: return f"{s}{a/1e6:.2f}M€"
    if a >= 1_000:     return f"{s}{round(a/1000)}k€"
    return f"{s}{a}€"

# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────

with st.sidebar:
    st.markdown("## ⚙️ Paramètres")

    st.markdown("**Communs**")
    r_bourse = st.slider("Rendement bourse (%/an)", 5.0, 15.0, 9.0, 0.5)
    r_immo   = st.slider("Appréciation immo (%/an)", 0.0, 4.0, 1.5, 0.5)

    st.markdown("---")
    st.markdown("**🔵 Scénario A — Immo locatif**")
    age_a   = st.slider("Âge d'achat — bien locatif", 25, 40, 25, 1)
    prix_a  = st.slider("Prix bien locatif (€)", 50_000, 300_000, 100_000, 5_000)
    loyer_a = st.slider("Loyer perçu (€/mois)", 300, 900, 500, 25)
    vie_a   = st.slider("Coût de vie — location (€/mois)", 100, 800, 300, 25)
    ep_a    = st.slider("Épargne bourse A (€/mois)", 0, 500, 200, 25)

    st.markdown("---")
    st.markdown("**🟠 Scénario B — Résidence principale**")
    age_b     = st.slider("Âge d'achat — résidence", 25, 45, 25, 1)
    prix_b    = st.slider("Prix résidence (€)", 100_000, 600_000, 300_000, 10_000)
    assur_b   = st.slider("Assurance habitation (€/mois)", 20, 150, 40, 5)
    taxe_b    = st.slider("Taxe foncière lissée (€/mois)", 30, 300, 100, 10)
    charges_b = st.slider("Charges copro/entretien (€/mois)", 0, 300, 80, 10)
    ep_b      = st.slider("Épargne bourse B (€/mois)", 0, 500, 150, 25)

    st.markdown("---")
    st.markdown("**🟢 Scénario C — Bourse → RP**")
    age_c    = st.slider("Âge d'achat — maison", 30, 55, 40, 1)
    prix_c   = st.slider("Prix maison (€)", 150_000, 600_000, 300_000, 10_000)
    loyer_c  = st.slider("Loyer payé locataire (€/mois)", 200, 1_200, 400, 25)
    ep_c     = st.slider("Épargne bourse C avant achat (€/mois)", 100, 700, 350, 25)
    ep_cpost = st.slider("Épargne bourse C après achat (€/mois)", 0, 400, 100, 25)

# ─────────────────────────────────────────────────────────────────────────────
# CALCULS
# ─────────────────────────────────────────────────────────────────────────────

params = dict(
    r_bourse=r_bourse, r_immo=r_immo,
    age_a=age_a, prix_a=prix_a, loyer_a=loyer_a, vie_a=vie_a, ep_a=ep_a,
    age_b=age_b, prix_b=prix_b, assur_b=assur_b, taxe_b=taxe_b,
    charges_b=charges_b, ep_b=ep_b,
    age_c=age_c, prix_c=prix_c, loyer_c=loyer_c, ep_c=ep_c, ep_cpost=ep_cpost,
)

df_a, df_b, df_c = simulate(params)

mens_a        = round(get_mensualite(prix_a * 0.8))
cf_net_a      = loyer_a - mens_a - vie_a - ep_a
mens_b        = round(get_mensualite(prix_b * 0.8))
charges_tot_b = assur_b + taxe_b + charges_b
sortie_b      = mens_b + charges_tot_b + ep_b
mens_c        = round(get_mensualite(prix_c * 0.8))
sortie_c_av   = loyer_c + ep_c
sortie_c_ap   = mens_c + ep_cpost

# ─────────────────────────────────────────────────────────────────────────────
# TITRE
# ─────────────────────────────────────────────────────────────────────────────

st.title("Simulation Patrimoniale — 3 Scénarios")
st.caption("Projection du patrimoine net de 25 à 70 ans · Crédit 3,5% / 20 ans · Apport 20%")

# ─────────────────────────────────────────────────────────────────────────────
# CARTES CASH FLOW
# ─────────────────────────────────────────────────────────────────────────────

st.markdown('<div class="section-title">Flux mensuels</div>', unsafe_allow_html=True)
col1, col2, col3 = st.columns(3)

cf_color = "pos" if cf_net_a >= 0 else "neg"
sign_a = "+" if cf_net_a >= 0 else ""

with col1:
    st.markdown(f"""
    <div class="cf-block">
        <div class="cf-title" style="color:{COL_A}">A — Immo locatif + bourse</div>
        <div class="cf-row"><span class="cf-key">Loyer perçu</span><span class="pos">+{loyer_a}€</span></div>
        <div class="cf-row"><span class="cf-key">Mensualité crédit</span><span class="neg">−{mens_a}€</span></div>
        <div class="cf-row"><span class="cf-key">Coût de vie</span><span class="neg">−{vie_a}€</span></div>
        <div class="cf-row"><span class="cf-key">Épargne bourse</span><span class="neg">−{ep_a}€</span></div>
        <div class="cf-sep"></div>
        <div class="cf-total"><span class="cf-key">Cash flow net</span><span class="{cf_color}">{sign_a}{cf_net_a}€/mois</span></div>
        <div class="cf-sep"></div>
        <div class="cf-row"><span class="cf-key">Apport (20%)</span><span class="neu">{fmt(prix_a * 0.2)}</span></div>
        <div class="cf-row"><span class="cf-key">Crédit</span><span class="neu">{fmt(prix_a * 0.8)}</span></div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
    <div class="cf-block">
        <div class="cf-title" style="color:{COL_B}">B — Résidence principale</div>
        <div class="cf-row"><span class="cf-key">Mensualité crédit</span><span class="neg">−{mens_b}€</span></div>
        <div class="cf-row"><span class="cf-key">Assurance hab.</span><span class="neg">−{assur_b}€</span></div>
        <div class="cf-row"><span class="cf-key">Taxe foncière</span><span class="neg">−{taxe_b}€</span></div>
        <div class="cf-row"><span class="cf-key">Charges/entretien</span><span class="neg">−{charges_b}€</span></div>
        <div class="cf-row"><span class="cf-key">Épargne bourse</span><span class="neg">−{ep_b}€</span></div>
        <div class="cf-sep"></div>
        <div class="cf-total"><span class="cf-key">Sortie totale</span><span class="neg">−{sortie_b}€/mois</span></div>
        <div class="cf-sep"></div>
        <div class="cf-row"><span class="cf-key">Apport (20%)</span><span class="neu">{fmt(prix_b * 0.2)}</span></div>
        <div class="cf-row"><span class="cf-key">Crédit</span><span class="neu">{fmt(prix_b * 0.8)}</span></div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
    <div class="cf-block">
        <div class="cf-title" style="color:{COL_C}">C — Bourse → RP (achat à {age_c} ans)</div>
        <div class="cf-row"><span class="cf-key">Loyer payé</span><span class="neg">−{loyer_c}€</span></div>
        <div class="cf-row"><span class="cf-key">Épargne bourse</span><span class="neg">−{ep_c}€</span></div>
        <div class="cf-sep"></div>
        <div class="cf-total"><span class="cf-key">Avant achat</span><span class="neg">−{sortie_c_av}€/mois</span></div>
        <div class="cf-sep"></div>
        <div class="cf-row"><span class="cf-key">Mensualité crédit</span><span class="neg">−{mens_c}€</span></div>
        <div class="cf-row"><span class="cf-key">Épargne bourse</span><span class="neg">−{ep_cpost}€</span></div>
        <div class="cf-sep"></div>
        <div class="cf-total"><span class="cf-key">Après achat</span><span class="neg">−{sortie_c_ap}€/mois</span></div>
        <div class="cf-sep"></div>
        <div class="cf-row"><span class="cf-key">Apport (20%)</span><span class="neu">{fmt(prix_c * 0.2)}</span></div>
        <div class="cf-row"><span class="cf-key">Crédit</span><span class="neu">{fmt(prix_c * 0.8)}</span></div>
    </div>
    """, unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# GRAPHIQUE PRINCIPAL
# ─────────────────────────────────────────────────────────────────────────────

st.markdown('<div class="section-title">Patrimoine net total</div>', unsafe_allow_html=True)

fig = go.Figure()
fig.add_trace(go.Scatter(
    x=df_a["age"], y=df_a["net"], name="A — Immo locatif + bourse",
    line=dict(color=COL_A, width=2.5),
    fill="tozeroy", fillcolor="rgba(59,130,246,0.08)",
    hovertemplate="<b>A</b> %{x} ans : <b>%{y:,.0f}€</b><extra></extra>"
))
fig.add_trace(go.Scatter(
    x=df_b["age"], y=df_b["net"], name="B — Résidence principale",
    line=dict(color=COL_B, width=2.5, dash="dot"),
    fill="tozeroy", fillcolor="rgba(249,115,22,0.08)",
    hovertemplate="<b>B</b> %{x} ans : <b>%{y:,.0f}€</b><extra></extra>"
))
fig.add_trace(go.Scatter(
    x=df_c["age"], y=df_c["net"], name="C — Bourse → Résidence principale",
    line=dict(color=COL_C, width=2.5, dash="dash"),
    fill="tozeroy", fillcolor="rgba(34,197,94,0.08)",
    hovertemplate="<b>C</b> %{x} ans : <b>%{y:,.0f}€</b><extra></extra>"
))

for age, label, color in [(age_a, "Achat A", COL_A), (age_b, "Achat B", COL_B), (age_c, "Achat C", COL_C)]:
    fig.add_vline(x=age, line_dash="dot", line_color=color, opacity=0.35,
                  annotation_text=f"{label} ({age} ans)",
                  annotation_font_color=color, annotation_font_size=10,
                  annotation_position="top")

fig.update_layout(
    height=400, margin=dict(l=0, r=0, t=40, b=0),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, font=dict(size=12)),
    xaxis=dict(title="Âge", tickmode="linear", tick0=25, dtick=5,
               gridcolor="rgba(255,255,255,0.05)", color="#94a3b8"),
    yaxis=dict(title="Patrimoine net (€)", tickformat=",.0f",
               gridcolor="rgba(255,255,255,0.05)", color="#94a3b8"),
    hovermode="x unified", font=dict(color="#e2e8f0"),
)
st.plotly_chart(fig, use_container_width=True)

# ─────────────────────────────────────────────────────────────────────────────
# DÉCOMPOSITION — barres empilées via subplots
# ─────────────────────────────────────────────────────────────────────────────

st.markdown('<div class="section-title">Décomposition immo / bourse par scénario</div>',
            unsafe_allow_html=True)

fig2 = make_subplots(
    rows=1, cols=3,
    subplot_titles=["A — Immo locatif", "B — Résidence principale", "C — Bourse → RP"],
)

SCENARIOS = [
    (df_a, "#1d4ed8", "#93c5fd", 1),
    (df_b, "#c2410c", "#fdba74", 2),
    (df_c, "#15803d", "#86efac", 3),
]

for df, c_immo, c_bourse, col in SCENARIOS:
    show = (col == 1)
    fig2.add_trace(go.Bar(
        x=df["age"], y=df["immo"], name="Immo",
        marker_color=c_immo, showlegend=show,
        hovertemplate="%{x} ans — immo : %{y:,.0f}€<extra></extra>",
    ), row=1, col=col)
    fig2.add_trace(go.Bar(
        x=df["age"], y=df["bourse"], name="Bourse",
        marker_color=c_bourse, showlegend=show,
        hovertemplate="%{x} ans — bourse : %{y:,.0f}€<extra></extra>",
    ), row=1, col=col)

fig2.update_layout(
    barmode="stack", height=280, margin=dict(l=0, r=0, t=40, b=0),
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    legend=dict(orientation="h", yanchor="bottom", y=1.08, xanchor="left", x=0, font=dict(size=11)),
    font=dict(color="#e2e8f0"), bargap=0,
)
fig2.update_xaxes(tickmode="linear", tick0=25, dtick=10,
                  gridcolor="rgba(255,255,255,0.04)", color="#94a3b8")
fig2.update_yaxes(tickformat=",.0f", gridcolor="rgba(255,255,255,0.04)", color="#94a3b8")
st.plotly_chart(fig2, use_container_width=True)

# ─────────────────────────────────────────────────────────────────────────────
# TABLEAU DE JALONS
# ─────────────────────────────────────────────────────────────────────────────

st.markdown('<div class="section-title">Jalons — tous les 5 ans</div>', unsafe_allow_html=True)

rows = []
for age in [25, 30, 35, 40, 45, 50, 55, 60, 65, 70]:
    a = df_a[df_a["age"] == age].iloc[0]
    b = df_b[df_b["age"] == age].iloc[0]
    c = df_c[df_c["age"] == age].iloc[0]
    mk = ("" + (" ★A" if age == age_a else "") + (" ★B" if age == age_b else "")
          + (" ★C" if age == age_c else ""))
    rows.append({
        "Âge": f"{age} ans{mk}",
        "A total": fmt(a["net"]), "A immo": fmt(a["immo"]), "A bourse": fmt(a["bourse"]),
        "B total": fmt(b["net"]), "B immo": fmt(b["immo"]), "B bourse": fmt(b["bourse"]),
        "C total": fmt(c["net"]), "C immo": fmt(c["immo"]), "C bourse": fmt(c["bourse"]),
    })

st.dataframe(pd.DataFrame(rows).set_index("Âge"), use_container_width=True)

# ─────────────────────────────────────────────────────────────────────────────
# HYPOTHÈSES
# ─────────────────────────────────────────────────────────────────────────────

with st.expander("Hypothèses du modèle"):
    st.markdown(f"""
- **Crédit** : 3,5%/an sur 20 ans dans les 3 scénarios. Apport 20% (liquidités propres, hors portefeuille bourse).
- **Scén. A** : charges immo = loyer perçu (cash flow immo neutre). Bourse capitalise dès le départ.
- **Scén. B** : résidence principale — pas de loyer perçu. Charges mensuelles = {charges_tot_b}€/mois.
- **Scén. C** : portefeuille bourse non utilisé comme apport. Épargne {ep_c}€/mois avant achat → {ep_cpost}€/mois après.
- **Appréciation immo** : dès la 1ère année de détention sur la valeur totale du bien.
- **Hors scope** : fiscalité (IR, IFI), frais de notaire (~8%), vacance locative, plus-values à la revente.
    """)

import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go

st.set_page_config(
    page_title="Simulation Patrimoniale",
    page_icon="📈",
    layout="wide"
)

st.title("Simulation Patrimoniale — 3 Scénarios")
st.markdown("Projection du patrimoine net de 25 à 70 ans selon trois stratégies d'investissement.")

# ─────────────────────────────────────────────
# FONCTIONS FINANCIÈRES
# ─────────────────────────────────────────────

def get_mensualite(principal, taux_annuel=0.035, duree_ans=20):
    if principal <= 0:
        return 0
    r = taux_annuel / 12
    n = duree_ans * 12
    return principal * r / (1 - (1 + r) ** (-n))

def build_schedule(principal, taux_annuel=0.035, duree_ans=20):
    if principal <= 0:
        return []
    r = taux_annuel / 12
    n = int(duree_ans * 12)
    mens = get_mensualite(principal, taux_annuel, duree_ans)
    cap = principal
    schedule = []
    for _ in range(n):
        interet = cap * r
        remb = min(mens - interet, cap)
        cap = max(0, cap - remb)
        schedule.append(cap)
    return schedule

def get_capital_restant(schedule, annees_owned):
    if not schedule or annees_owned <= 0:
        return schedule[0] if schedule else 0
    if annees_owned >= 20:
        return 0
    idx = min(annees_owned * 12 - 1, len(schedule) - 1)
    return schedule[idx]

def simulate(params):
    START, END = 25, 70
    p = params

    sched_a = build_schedule(p["prix_a"] * 0.8)
    sched_b = build_schedule(p["prix_b"] * 0.8)
    sched_c = build_schedule(p["prix_c"] * 0.8)

    a_res, b_res, c_res = [], [], []
    bourse_a, immo_val_a = 0.0, 0.0
    bourse_b, immo_val_b = 0.0, 0.0
    bourse_c, immo_val_c = 0.0, 0.0

    for y in range(END - START + 1):
        age = START + y

        # ── SCÉNARIO A : immo locatif + bourse ──
        if age >= p["age_a"]:
            yo = age - p["age_a"]
            if yo == 0:
                immo_val_a = p["prix_a"]
            immo_val_a *= (1 + p["r_immo"] / 100)
            cap = get_capital_restant(sched_a, yo + 1)
            bourse_a = bourse_a * (1 + p["r_bourse"] / 100) + p["ep_a"] * 12
            equite_a = max(0, immo_val_a - cap)
        else:
            bourse_a = bourse_a * (1 + p["r_bourse"] / 100) + p["ep_a"] * 12
            equite_a = 0
        a_res.append({"age": age, "immo": round(equite_a), "bourse": round(bourse_a)})

        # ── SCÉNARIO B : résidence principale dès le départ ──
        if age >= p["age_b"]:
            yo = age - p["age_b"]
            if yo == 0:
                immo_val_b = p["prix_b"]
            immo_val_b *= (1 + p["r_immo"] / 100)
            cap = get_capital_restant(sched_b, yo + 1)
            bourse_b = bourse_b * (1 + p["r_bourse"] / 100) + p["ep_b"] * 12
            equite_b = max(0, immo_val_b - cap)
        else:
            bourse_b = bourse_b * (1 + p["r_bourse"] / 100) + p["ep_b"] * 12
            equite_b = 0
        b_res.append({"age": age, "immo": round(equite_b), "bourse": round(bourse_b)})

        # ── SCÉNARIO C : bourse pure → résidence principale ──
        if age >= p["age_c"]:
            yo = age - p["age_c"]
            if yo == 0:
                immo_val_c = p["prix_c"]
            immo_val_c *= (1 + p["r_immo"] / 100)
            cap = get_capital_restant(sched_c, yo + 1)
            bourse_c = bourse_c * (1 + p["r_bourse"] / 100) + p["ep_cpost"] * 12
            equite_c = max(0, immo_val_c - cap)
        else:
            bourse_c = bourse_c * (1 + p["r_bourse"] / 100) + p["ep_c"] * 12
            equite_c = 0
        c_res.append({"age": age, "immo": round(equite_c), "bourse": round(bourse_c)})

    return (
        pd.DataFrame(a_res),
        pd.DataFrame(b_res),
        pd.DataFrame(c_res),
    )

def fmt_eur(n):
    n = int(n)
    if abs(n) >= 1_000_000:
        return f"{n/1e6:.2f}M€"
    if abs(n) >= 1_000:
        return f"{round(n/1000)}k€"
    return f"{n}€"

# ─────────────────────────────────────────────
# SIDEBAR — PARAMÈTRES
# ─────────────────────────────────────────────

with st.sidebar:
    st.header("⚙️ Paramètres")

    st.subheader("Communs")
    r_bourse = st.slider("Rendement bourse (%/an)", 5.0, 15.0, 9.0, 0.5)
    r_immo   = st.slider("Appréciation immo (%/an)", 0.0, 4.0, 1.5, 0.5)

    st.markdown("---")
    st.subheader("🔵 Scénario A — Immo locatif + bourse")
    age_a   = st.slider("Âge d'achat du bien locatif", 25, 40, 25, 1, key="age_a")
    prix_a  = st.slider("Prix du bien locatif (€)", 50_000, 300_000, 100_000, 5_000, key="prix_a",
                        format="%d€")
    loyer_a = st.slider("Loyer perçu (€/mois)", 300, 900, 500, 25, key="loyer_a")
    vie_a   = st.slider("Coût de vie mensuel — location (€)", 100, 800, 300, 25, key="vie_a")
    ep_a    = st.slider("Épargne bourse mensuelle (€)", 0, 500, 200, 25, key="ep_a")

    st.markdown("---")
    st.subheader("🟠 Scénario B — Résidence principale")
    age_b     = st.slider("Âge d'achat de la résidence", 25, 45, 25, 1, key="age_b")
    prix_b    = st.slider("Prix de la résidence (€)", 100_000, 600_000, 300_000, 10_000, key="prix_b",
                          format="%d€")
    assur_b   = st.slider("Assurance habitation (€/mois)", 20, 150, 40, 5, key="assur_b")
    taxe_b    = st.slider("Taxe foncière — lissée (€/mois)", 30, 300, 100, 10, key="taxe_b")
    charges_b = st.slider("Charges copro / entretien (€/mois)", 0, 300, 80, 10, key="charges_b")
    ep_b      = st.slider("Épargne bourse mensuelle (€)", 0, 500, 150, 25, key="ep_b")

    st.markdown("---")
    st.subheader("🟢 Scénario C — Bourse → Résidence principale")
    age_c    = st.slider("Âge d'achat de la maison", 30, 55, 40, 1, key="age_c")
    prix_c   = st.slider("Prix maison (€)", 150_000, 600_000, 300_000, 10_000, key="prix_c",
                         format="%d€")
    loyer_c  = st.slider("Loyer payé — locataire (€/mois)", 200, 1200, 400, 25, key="loyer_c")
    ep_c     = st.slider("Épargne bourse avant achat (€/mois)", 100, 700, 350, 25, key="ep_c")
    ep_cpost = st.slider("Épargne bourse après achat (€/mois)", 0, 400, 100, 25, key="ep_cpost")

# ─────────────────────────────────────────────
# CALCULS
# ─────────────────────────────────────────────

params = dict(
    r_bourse=r_bourse, r_immo=r_immo,
    age_a=age_a, prix_a=prix_a, loyer_a=loyer_a, vie_a=vie_a, ep_a=ep_a,
    age_b=age_b, prix_b=prix_b, assur_b=assur_b, taxe_b=taxe_b,
    charges_b=charges_b, ep_b=ep_b,
    age_c=age_c, prix_c=prix_c, loyer_c=loyer_c, ep_c=ep_c, ep_cpost=ep_cpost,
)

df_a, df_b, df_c = simulate(params)
df_a["net"] = df_a["immo"] + df_a["bourse"]
df_b["net"] = df_b["immo"] + df_b["bourse"]
df_c["net"] = df_c["immo"] + df_c["bourse"]

# ─────────────────────────────────────────────
# CARTES CASH FLOW
# ─────────────────────────────────────────────

mens_a = round(get_mensualite(prix_a * 0.8))
cf_net_a = loyer_a - mens_a - vie_a - ep_a

mens_b = round(get_mensualite(prix_b * 0.8))
charges_b_total = assur_b + taxe_b + charges_b
sortie_b = mens_b + charges_b_total + ep_b

mens_c = round(get_mensualite(prix_c * 0.8))
sortie_c_av = loyer_c + ep_c
sortie_c_ap = mens_c + ep_cpost

col1, col2, col3, col4, col5, col6 = st.columns(6)
with col1:
    st.metric("A — Mensualité crédit", f"-{mens_a}€/mois")
with col2:
    delta_color = "normal" if cf_net_a >= 0 else "inverse"
    st.metric("A — Cash flow net", f"{cf_net_a:+d}€/mois",
              help="Loyer perçu − mensualité − vie − épargne bourse")
with col3:
    st.metric("B — Sortie mensuelle", f"-{sortie_b}€/mois",
              help="Crédit + assurance + taxe + charges + épargne bourse")
with col4:
    st.metric("B — Apport RP", fmt_eur(prix_b * 0.2))
with col5:
    st.metric("C — Sortie avant achat", f"-{sortie_c_av}€/mois",
              help="Loyer + épargne bourse")
with col6:
    st.metric("C — Sortie après achat", f"-{sortie_c_ap}€/mois",
              help="Mensualité crédit + épargne bourse")

# ─────────────────────────────────────────────
# GRAPHIQUE PRINCIPAL
# ─────────────────────────────────────────────

fig = go.Figure()

fig.add_trace(go.Scatter(
    x=df_a["age"], y=df_a["net"],
    name="A — Immo locatif + bourse",
    line=dict(color="#185FA5", width=2),
    fill="tozeroy", fillcolor="rgba(24,95,165,0.07)",
    hovertemplate="<b>Scén. A</b> — %{x} ans : %{y:,.0f}€<extra></extra>"
))

fig.add_trace(go.Scatter(
    x=df_b["age"], y=df_b["net"],
    name="B — Résidence principale",
    line=dict(color="#D85A30", width=2, dash="dot"),
    fill="tozeroy", fillcolor="rgba(216,90,48,0.07)",
    hovertemplate="<b>Scén. B</b> — %{x} ans : %{y:,.0f}€<extra></extra>"
))

fig.add_trace(go.Scatter(
    x=df_c["age"], y=df_c["net"],
    name="C — Bourse → Résidence principale",
    line=dict(color="#1D9E75", width=2, dash="dash"),
    fill="tozeroy", fillcolor="rgba(29,158,117,0.07)",
    hovertemplate="<b>Scén. C</b> — %{x} ans : %{y:,.0f}€<extra></extra>"
))

# Marqueurs d'achat
for age, label, color in [
    (age_a, f"Achat A ({age_a} ans)", "#185FA5"),
    (age_b, f"Achat B ({age_b} ans)", "#D85A30"),
    (age_c, f"Achat C ({age_c} ans)", "#1D9E75"),
]:
    fig.add_vline(x=age, line_dash="dot", line_color=color, opacity=0.4,
                  annotation_text=label, annotation_position="top",
                  annotation_font_color=color, annotation_font_size=11)

fig.update_layout(
    height=420,
    margin=dict(l=0, r=0, t=30, b=0),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    xaxis=dict(title="Âge", tickmode="linear", tick0=25, dtick=5),
    yaxis=dict(title="Patrimoine net (€)", tickformat=",.0f"),
    hovermode="x unified",
    plot_bgcolor="rgba(0,0,0,0)",
    paper_bgcolor="rgba(0,0,0,0)",
)
st.plotly_chart(fig, use_container_width=True)

# ─────────────────────────────────────────────
# GRAPHIQUE DÉCOMPOSITION IMMO / BOURSE
# ─────────────────────────────────────────────

st.subheader("Décomposition immo / bourse par scénario")
col_ga, col_gb, col_gc = st.columns(3)

def stacked_chart(df, title, color_immo, color_bourse):
    fig2 = go.Figure()
    fig2.add_trace(go.Scatter(
        x=df["age"], y=df["immo"], name="Immo",
        stackgroup="one", line=dict(color=color_immo, width=1),
        fillcolor=color_immo+"55",
        hovertemplate="%{x} ans — immo : %{y:,.0f}€<extra></extra>"
    ))
    fig2.add_trace(go.Scatter(
        x=df["age"], y=df["bourse"], name="Bourse",
        stackgroup="one", line=dict(color=color_bourse, width=1),
        fillcolor=color_bourse+"55",
        hovertemplate="%{x} ans — bourse : %{y:,.0f}€<extra></extra>"
    ))
    fig2.update_layout(
        title=title, height=250,
        margin=dict(l=0, r=0, t=30, b=0),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
        xaxis=dict(tickmode="linear", tick0=25, dtick=10),
        yaxis=dict(tickformat=",.0f"),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig2

with col_ga:
    st.plotly_chart(stacked_chart(df_a, "A — Immo locatif", "#185FA5", "#85B7EB"), use_container_width=True)
with col_gb:
    st.plotly_chart(stacked_chart(df_b, "B — Résidence principale", "#D85A30", "#F0997B"), use_container_width=True)
with col_gc:
    st.plotly_chart(stacked_chart(df_c, "C — Bourse → RP", "#1D9E75", "#5DCAA5"), use_container_width=True)

# ─────────────────────────────────────────────
# TABLEAU DE JALONS
# ─────────────────────────────────────────────

st.subheader("Jalons patrimoniaux — tous les 5 ans")

milestones = [25, 30, 35, 40, 45, 50, 55, 60, 65, 70]
rows = []
for age in milestones:
    a = df_a[df_a["age"] == age].iloc[0]
    b = df_b[df_b["age"] == age].iloc[0]
    c = df_c[df_c["age"] == age].iloc[0]
    marker = ""
    if age == age_a: marker += " ★A"
    if age == age_b: marker += " ★B"
    if age == age_c: marker += " ★C"
    rows.append({
        "Âge": f"{age} ans{marker}",
        "A total": fmt_eur(a["net"]),
        "A immo": fmt_eur(a["immo"]),
        "A bourse": fmt_eur(a["bourse"]),
        "B total": fmt_eur(b["net"]),
        "B immo": fmt_eur(b["immo"]),
        "B bourse": fmt_eur(b["bourse"]),
        "C total": fmt_eur(c["net"]),
        "C immo": fmt_eur(c["immo"]),
        "C bourse": fmt_eur(c["bourse"]),
    })

df_table = pd.DataFrame(rows).set_index("Âge")
st.dataframe(df_table, use_container_width=True)

# ─────────────────────────────────────────────
# NOTE MÉTHODOLOGIQUE
# ─────────────────────────────────────────────

with st.expander("Hypothèses du modèle"):
    st.markdown(f"""
- **Crédit** : 3,5%/an sur 20 ans dans les 3 scénarios, apport 20% (liquidités propres, hors portefeuille bourse).
- **Scén. A** : charges immo = loyer perçu (cash flow immo neutre). Bourse capitalise dès le départ.
- **Scén. B** : résidence principale — pas de loyer perçu. Charges mensuelles (assurance {assur_b}€ + taxe {taxe_b}€ + entretien {charges_b}€) = {charges_b_total}€/mois de coûts de possession.
- **Scén. C** : portefeuille bourse non utilisé comme apport (20% = liquidités séparées). Épargne bourse passe de {ep_c}€ à {ep_cpost}€/mois après l'achat.
- **Appréciation immo** : s'applique dès la première année de détention, sur la valeur totale du bien.
- Hors scope : fiscalité revenus locatifs, IFI, frais de notaire (~8%), vacance locative, plus-values à la revente.
    """)

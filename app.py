"""
Interface Streamlit — À CRÉER PAR VOUS pour le jury.

Le jury lancera :  streamlit run app.py

Règles :
  - Ne modifiez pas l'appel à detect_fraud / load_transactions (contrat technique).
  - Personnalisez render_interface() : clarté, intuitivité, compréhension pour un public non technique.
  - L'interface n'est PAS notée par la CI ; elle sert au jury pour repêcher et comparer les candidats.
"""

from pathlib import Path

import streamlit as st

from fraud_detection import detect_fraud, load_transactions

SAMPLE_CSV = Path(__file__).parent / "data" / "sample_transactions.csv"


def render_interface(transactions: list[dict], results: list[dict]) -> None:
    by_id = {t["transaction_id"]: t for t in transactions}
    alerts = [r for r in results if r.get("is_suspicious")]
    safe = len(results) - len(alerts)

    col1, col2, col3 = st.columns(3)
    col1.metric("Transactions analysées", len(results))
    col2.metric("Alertes fraude", len(alerts))
    col3.metric("Transactions normales", safe)

    st.divider()

    view = st.radio(
        "Afficher",
        ["Toutes", "Suspectes uniquement", "Normales uniquement"],
        horizontal=True,
    )

    rows = []
    for r in results:
        if view == "Suspectes uniquement" and not r["is_suspicious"]:
            continue
        if view == "Normales uniquement" and r["is_suspicious"]:
            continue
        tx = by_id.get(r["transaction_id"], {})
        rows.append({
            "Statut": "🚨 Suspecte" if r["is_suspicious"] else "✅ Normale",
            "ID": r["transaction_id"],
            "Client": tx.get("user_id", "—"),
            "Montant": tx.get("amount"),
            "Devise": tx.get("currency", "—"),
            "Pays": tx.get("country") or "—",
            "Commerçant": tx.get("merchant", "—"),
            "Score": r["fraud_score"],
            "Raison": r["reason"],
        })

    st.dataframe(rows, use_container_width=True, hide_index=True)

    if alerts:
        st.subheader("Détail des alertes")
        for r in alerts:
            tx = by_id.get(r["transaction_id"], {})
            with st.expander(f"🚨 {r['transaction_id']} — {tx.get('user_id', '?')}"):
                st.markdown(f"**Pourquoi ?** {r['reason']}")
                st.markdown(f"**Score de risque :** {r['fraud_score']:.0%}")
                st.markdown(
                    f"**Transaction :** {tx.get('amount')} {tx.get('currency')} "
                    f"chez {tx.get('merchant')} ({tx.get('country') or 'pays inconnu'})"
                )


def main() -> None:
    st.set_page_config(
        page_title="Détection de fraude — Hackathon INTELO2026",
        page_icon="🛡️",
        layout="wide",
    )

    st.title("Détection de fraude financière")
    st.caption("Hackathon INTELO2026 — interface participant · évaluée par le jury")

    with st.sidebar:
        st.header("Charger des données")
        use_sample = st.toggle("Utiliser le fichier d'exemple", value=True)
        transactions: list[dict] = []

        if use_sample:
            transactions = load_transactions(str(SAMPLE_CSV))
            st.success(f"{len(transactions)} transactions (exemple)")
        else:
            uploaded = st.file_uploader("Importer un CSV", type=["csv"])
            if uploaded:
                tmp = Path(".streamlit_upload.csv")
                tmp.write_bytes(uploaded.getvalue())
                transactions = load_transactions(str(tmp))
                tmp.unlink(missing_ok=True)
                st.success(f"{len(transactions)} transactions importées")

        st.divider()
        st.markdown(
            "**Jury :** évaluez l'ergonomie et la clarté de l'écran principal, "
            "pas seulement le score des tests."
        )

    if not transactions:
        st.info("Chargez des transactions (barre latérale) puis lancez l'analyse.")
        return

    if st.button("Analyser", type="primary"):
        try:
            results = detect_fraud(transactions)
        except NotImplementedError:
            st.error("Implémentez d'abord `detect_fraud` dans `fraud_detection.py`.")
            return
        except Exception as exc:
            st.error(f"Erreur : {exc}")
            return

        render_interface(transactions, results)


if __name__ == "__main__":
    main()

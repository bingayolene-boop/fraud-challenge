"""
Défi — Détection de fraude financière.

Vous devez implémenter la fonction `detect_fraud`.
La fonction `load_transactions` vous est FOURNIE (ne la modifiez pas).
"""

import csv
from datetime import datetime

REQUIRED_FIELDS = ("transaction_id", "user_id", "timestamp", "country")
AMOUNT_FACTOR = 5
TRAVEL_MAX_HOURS = 2
FREQ_WINDOW_MINUTES = 60
FREQ_MAX_IN_WINDOW = 5


def load_transactions(path):
    """Lit un fichier CSV de transactions et renvoie une liste de dicts."""
    transactions = []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            transactions.append(_clean_row(row))
    return transactions


def _clean_row(row):
    def get(key):
        v = row.get(key)
        return v.strip() if isinstance(v, str) and v.strip() != "" else None

    amount_raw = get("amount")
    try:
        amount = float(amount_raw) if amount_raw is not None else None
    except ValueError:
        amount = None

    card_raw = get("card_present")
    if card_raw is None:
        card_present = None
    else:
        card_present = card_raw.lower() in ("true", "1", "yes", "oui")

    return {
        "transaction_id": get("transaction_id"),
        "timestamp": get("timestamp"),
        "user_id": get("user_id"),
        "amount": amount,
        "currency": get("currency"),
        "merchant": get("merchant"),
        "country": get("country"),
        "card_present": card_present,
    }


def _parse_ts(ts):
    if ts is None:
        return None
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


def _missing_fields(tx):
    missing = []
    for field in REQUIRED_FIELDS:
        value = tx.get(field)
        if value is None:
            missing.append(field)
            continue
        if field == "timestamp" and _parse_ts(value) is None:
            missing.append(field)
    return missing


def _find_duplicate_ids(transactions):
    counts = {}
    for tx in transactions:
        tid = tx.get("transaction_id")
        if tid:
            counts[tid] = counts.get(tid, 0) + 1
    return {tid for tid, count in counts.items() if count > 1}


def _find_content_duplicates(transactions):
    """Repère les répétitions exactes (hors transaction_id)."""
    seen = {}
    duplicate_ids = set()
    for tx in transactions:
        tid = tx.get("transaction_id")
        key = (
            tx.get("user_id"),
            tx.get("amount"),
            tx.get("timestamp"),
            tx.get("merchant"),
            tx.get("country"),
        )
        if key in seen:
            duplicate_ids.add(tid)
            duplicate_ids.add(seen[key])
        elif tid:
            seen[key] = tid
    return duplicate_ids


def _find_impossible_travel_ids(transactions, max_hours=TRAVEL_MAX_HOURS):
    suspicious_ids = set()
    last_by_user = {}

    for tx in transactions:
        user = tx.get("user_id")
        country = tx.get("country")
        ts = _parse_ts(tx.get("timestamp"))
        tid = tx.get("transaction_id")

        if not user or not country or not ts or not tid:
            continue

        prev = last_by_user.get(user)
        if prev and prev["country"] != country:
            delta_hours = (ts - prev["timestamp"]).total_seconds() / 3600
            if 0 <= delta_hours <= max_hours:
                suspicious_ids.add(tid)
                suspicious_ids.add(prev["transaction_id"])

        last_by_user[user] = {
            "country": country,
            "timestamp": ts,
            "transaction_id": tid,
        }

    return suspicious_ids


def _is_amount_unusual(amount, past_amounts, factor=AMOUNT_FACTOR):
    if len(past_amounts) < 2:
        return False
    average = sum(past_amounts) / len(past_amounts)
    return amount > average * factor


def _is_high_frequency(past_timestamps, current_ts, window_minutes=FREQ_WINDOW_MINUTES):
    if current_ts is None:
        return False
    recent = 0
    for ts in past_timestamps:
        if ts is None:
            continue
        delta_minutes = (current_ts - ts).total_seconds() / 60
        if 0 <= delta_minutes <= window_minutes:
            recent += 1
    return recent + 1 >= FREQ_MAX_IN_WINDOW


def _record_user_activity(history, user, amount, timestamp):
    if not user:
        return
    entry = history.setdefault(user, {"amounts": [], "timestamps": []})
    entry["amounts"].append(amount)
    entry["timestamps"].append(timestamp)


def detect_fraud(transactions):
    """Analyse une liste de transactions et renvoie un verdict pour chacune.

    Retour : list[dict] avec transaction_id, fraud_score (0-1),
    is_suspicious (bool), reason (str) — un résultat par transaction, même ordre.
    """
    travel_ids = _find_impossible_travel_ids(transactions)
    duplicate_ids = _find_duplicate_ids(transactions)
    content_dup_ids = _find_content_duplicates(transactions)
    history = {}
    results = []

    for tx in transactions:
        tid = tx.get("transaction_id")
        amount = tx.get("amount")
        user = tx.get("user_id")
        ts = _parse_ts(tx.get("timestamp"))
        user_hist = history.get(user, {"amounts": [], "timestamps": []})

        if amount is None or amount <= 0:
            results.append({
                "transaction_id": tid,
                "fraud_score": 0.9,
                "is_suspicious": True,
                "reason": "Montant nul ou négatif",
            })
            continue

        missing = _missing_fields(tx)
        if missing:
            results.append({
                "transaction_id": tid,
                "fraud_score": 0.85,
                "is_suspicious": True,
                "reason": f"Champs obligatoires manquants: {', '.join(missing)}",
            })
            _record_user_activity(history, user, amount, ts)
            continue

        if tid in duplicate_ids:
            results.append({
                "transaction_id": tid,
                "fraud_score": 0.87,
                "is_suspicious": True,
                "reason": "Identifiant de transaction en doublon",
            })
            _record_user_activity(history, user, amount, ts)
            continue

        if tid in content_dup_ids:
            results.append({
                "transaction_id": tid,
                "fraud_score": 0.86,
                "is_suspicious": True,
                "reason": "Transaction en doublon",
            })
            _record_user_activity(history, user, amount, ts)
            continue

        if tid in travel_ids:
            results.append({
                "transaction_id": tid,
                "fraud_score": 0.88,
                "is_suspicious": True,
                "reason": "Deux pays différents en trop peu de temps",
            })
            _record_user_activity(history, user, amount, ts)
            continue

        if _is_high_frequency(user_hist["timestamps"], ts):
            results.append({
                "transaction_id": tid,
                "fraud_score": 0.86,
                "is_suspicious": True,
                "reason": "Fréquence anormale de transactions",
            })
            _record_user_activity(history, user, amount, ts)
            continue

        if _is_amount_unusual(amount, user_hist["amounts"]):
            results.append({
                "transaction_id": tid,
                "fraud_score": 0.9,
                "is_suspicious": True,
                "reason": "Montant très supérieur à l'habitude du client",
            })
            _record_user_activity(history, user, amount, ts)
            continue

        results.append({
            "transaction_id": tid,
            "fraud_score": 0.0,
            "is_suspicious": False,
            "reason": "Transaction conforme au profil du client",
        })
        _record_user_activity(history, user, amount, ts)

    return results

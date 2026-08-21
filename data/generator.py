"""
ARGUS Synthetic Data Generator
================================
Generates a realistic synthetic e-commerce dataset with labeled fraud rings.

Outputs
-------
accounts.csv         — one row per account with behavioural features
transactions.csv     — one row per transaction
edges_raw.csv        — raw (account_a, account_b, edge_type) shared-identifier pairs
ring_labels.csv      — ground-truth mapping of account → ring_id (NaN for legit)
"""

import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd

# Allow running as a script from the project root
sys.path.insert(0, str(Path(__file__).parent.parent))
import config as cfg

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _clip_rate(arr: np.ndarray) -> np.ndarray:
    """Clip values to [0, 1] for rate columns."""
    return np.clip(arr, 0.0, 1.0)


def _positive(arr: np.ndarray) -> np.ndarray:
    """Clip values to [0, ∞) for non-negative columns."""
    return np.maximum(arr, 0.0)


# ---------------------------------------------------------------------------
# Legitimate Account Generation
# ---------------------------------------------------------------------------

def _generate_legitimate_accounts(n: int, rng: np.random.Generator) -> pd.DataFrame:
    """
    Simulate n legitimate accounts with realistic behavioural features.

    Returns a DataFrame with columns:
        account_id, account_age_days, transaction_velocity,
        avg_order_value, refund_rate, promo_usage_rate,
        device_id, ip_id, address_id, payment_id, is_fraud_ring
    """
    account_ids = np.arange(n)

    age = _positive(
        rng.normal(cfg.LEGIT_ACCOUNT_AGE_MEAN, cfg.LEGIT_ACCOUNT_AGE_STD, n)
    ).astype(int)

    velocity = _positive(
        rng.normal(cfg.LEGIT_TX_VELOCITY_MEAN, cfg.LEGIT_TX_VELOCITY_STD, n)
    )

    aov = _positive(
        rng.normal(cfg.LEGIT_AOV_MEAN, cfg.LEGIT_AOV_STD, n)
    )

    refund_rate = _clip_rate(
        rng.normal(cfg.LEGIT_REFUND_RATE_MEAN, cfg.LEGIT_REFUND_RATE_STD, n)
    )

    promo_rate = _clip_rate(
        rng.normal(cfg.LEGIT_PROMO_RATE_MEAN, cfg.LEGIT_PROMO_RATE_STD, n)
    )

    # Assign shared identifiers (each legitimate account gets independent draws
    # with some realistic sharing — e.g., households sharing an IP/address)
    device_ids = rng.integers(0, cfg.NUM_DEVICES, n)
    ip_ids = rng.integers(0, cfg.NUM_IPS, n)
    address_ids = rng.integers(0, cfg.NUM_ADDRESSES, n)
    payment_ids = rng.integers(0, cfg.NUM_PAYMENT_INSTR, n)

    # Natural sharing: ~3% of legitimate accounts share an address (households).
    # Household addresses are drawn from a SMALL pool (5000 IDs) distinct from
    # the main pool, ensuring most legitimate accounts have unique addresses.
    # We keep the rate low to avoid creating a dense legitimate address-sharing mesh.
    shared_addr_mask = rng.random(n) < 0.03
    # Household IDs live at the END of the address space (beyond NUM_ADDRESSES)
    # so they don't collide with ring-injected address IDs
    HOUSEHOLD_POOL_SIZE = 5_000
    HOUSEHOLD_ID_OFFSET = cfg.NUM_ADDRESSES + cfg.NUM_FRAUD_RINGS + 1
    household_pool = rng.integers(
        HOUSEHOLD_ID_OFFSET,
        HOUSEHOLD_ID_OFFSET + HOUSEHOLD_POOL_SIZE,
        shared_addr_mask.sum(),
    )
    address_ids[shared_addr_mask] = household_pool

    return pd.DataFrame(
        {
            "account_id": account_ids,
            "account_age_days": age,
            "transaction_velocity": velocity.round(3),
            "avg_order_value": aov.round(2),
            "refund_rate": refund_rate.round(4),
            "promo_usage_rate": promo_rate.round(4),
            "device_id": device_ids,
            "ip_id": ip_ids,
            "address_id": address_ids,
            "payment_id": payment_ids,
            "is_fraud_ring": False,
            "ring_id": pd.NA,
        }
    )


# ---------------------------------------------------------------------------
# Fraud Ring Injection
# ---------------------------------------------------------------------------

def _inject_fraud_rings(
    accounts: pd.DataFrame,
    rng: np.random.Generator,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    Overwrite a subset of accounts to belong to fraud rings.

    Strategy
    --------
    For each ring of size k:
      - Pick k accounts at random from the legitimate pool
      - Assign shared device/IP/address/payment IDs according to
        the configured sharing probabilities
      - Overwrite behavioural features with ring-typical values

    Returns
    -------
    accounts_df  — updated accounts DataFrame
    ring_labels  — DataFrame with (account_id, ring_id)
    """
    ring_records: list[dict] = []
    ring_id_counter = 0

    # Unique identifier pools dedicated to fraud rings (offset from legit pool)
    # This ensures ring identifiers are NOT accidentally shared with legit accounts
    RING_DEVICE_OFFSET = cfg.NUM_DEVICES
    RING_IP_OFFSET = cfg.NUM_IPS
    RING_ADDRESS_OFFSET = cfg.NUM_ADDRESSES
    RING_PAYMENT_OFFSET = cfg.NUM_PAYMENT_INSTR

    available_indices = accounts.index.tolist()
    rng.shuffle(available_indices)
    pool_cursor = 0

    for _ in range(cfg.NUM_FRAUD_RINGS):
        ring_size = int(rng.integers(cfg.RING_SIZE_MIN, cfg.RING_SIZE_MAX + 1))

        if pool_cursor + ring_size > len(available_indices):
            log.warning("Ran out of available accounts for ring injection; stopping early.")
            break

        idx = available_indices[pool_cursor : pool_cursor + ring_size]
        pool_cursor += ring_size

        # --- Per-ring identifier sharing simulation ---
        # Real fraud rings vary significantly in how many identifier types they
        # actually share. Some rings share all 4 (highly coordinated), others
        # share only 1–2 (loosely coordinated, harder to detect).
        # We draw the number of active identifier types from a discrete
        # distribution weighted toward 2–3 types, making harder rings common.
        num_active_ident_types = int(rng.choice(
            [1, 2, 3, 4],
            p=cfg.RING_IDENT_TYPE_PROBS,
        ))
        # Shuffle identifier types and take the first num_active_ident_types
        ident_types = list(rng.permutation(["device", "ip", "address", "payment"]))
        active_ident_types = set(ident_types[:num_active_ident_types])

        # Scale individual sharing probabilities: active types use the configured
        # probability; inactive types fall back to 0 (members get their own id)
        device_prob = cfg.RING_SHARED_DEVICE_PROB if "device" in active_ident_types else 0.0
        ip_prob = cfg.RING_SHARED_IP_PROB if "ip" in active_ident_types else 0.0
        address_prob = cfg.RING_SHARED_ADDRESS_PROB if "address" in active_ident_types else 0.0
        payment_prob = cfg.RING_SHARED_PAYMENT_PROB if "payment" in active_ident_types else 0.0

        # --- Shared identifiers for this ring ---
        ring_device = RING_DEVICE_OFFSET + ring_id_counter
        ring_ip = RING_IP_OFFSET + ring_id_counter
        ring_address = RING_ADDRESS_OFFSET + ring_id_counter
        ring_payment = RING_PAYMENT_OFFSET + ring_id_counter

        for i in idx:
            row = accounts.loc[i]

            # Assign shared identifiers with per-ring probabilities
            new_device = (
                ring_device
                if device_prob > 0 and rng.random() < device_prob
                else int(row["device_id"])
            )
            new_ip = (
                ring_ip
                if ip_prob > 0 and rng.random() < ip_prob
                else int(row["ip_id"])
            )
            new_address = (
                ring_address
                if address_prob > 0 and rng.random() < address_prob
                else int(row["address_id"])
            )
            new_payment = (
                ring_payment
                if payment_prob > 0 and rng.random() < payment_prob
                else int(row["payment_id"])
            )

            # Overwrite behavioural features with ring-typical values
            accounts.at[i, "account_age_days"] = int(
                rng.integers(10, cfg.RING_ACCOUNT_AGE_MAX_DAYS + 1)
            )
            accounts.at[i, "transaction_velocity"] = round(
                float(_positive(
                    rng.normal(
                        cfg.LEGIT_TX_VELOCITY_MEAN * cfg.RING_VELOCITY_MULTIPLIER,
                        cfg.LEGIT_TX_VELOCITY_STD,
                        1,
                    )
                )[0]),
                3,
            )
            accounts.at[i, "refund_rate"] = round(
                float(_clip_rate(
                    rng.normal(cfg.RING_REFUND_RATE_MEAN, 0.12, 1)  # wider std than before
                )[0]),
                4,
            )
            accounts.at[i, "promo_usage_rate"] = round(
                float(_clip_rate(
                    rng.normal(cfg.RING_PROMO_USAGE_RATE_MEAN, 0.15, 1)  # wider std than before
                )[0]),
                4,
            )
            accounts.at[i, "device_id"] = new_device
            accounts.at[i, "ip_id"] = new_ip
            accounts.at[i, "address_id"] = new_address
            accounts.at[i, "payment_id"] = new_payment
            accounts.at[i, "is_fraud_ring"] = True
            accounts.at[i, "ring_id"] = ring_id_counter

            ring_records.append({"account_id": int(accounts.at[i, "account_id"]), "ring_id": ring_id_counter})

        ring_id_counter += 1


    ring_labels = pd.DataFrame(ring_records)
    return accounts, ring_labels


# ---------------------------------------------------------------------------
# Transaction Generation
# ---------------------------------------------------------------------------

def _generate_transactions(
    accounts: pd.DataFrame,
    rng: np.random.Generator,
) -> pd.DataFrame:
    """
    Generate synthetic transactions using fully vectorised NumPy operations.

    Strategy
    --------
    1. Sample a transaction count per account from a Poisson distribution
       (λ = velocity × 12 months, minimum 1).
    2. Use np.repeat to replicate account-level arrays to transaction level.
    3. Sample timestamps, amounts, refund flags, and promo flags all at once.

    Each transaction row:
        transaction_id, account_id, amount, is_refund, used_promo, timestamp
    """
    start_epoch = pd.Timestamp("2024-01-01").timestamp()
    end_epoch = pd.Timestamp("2024-12-31").timestamp()

    n = len(accounts)
    velocities = accounts["transaction_velocity"].values
    aovs = accounts["avg_order_value"].values
    refund_rates = accounts["refund_rate"].values
    promo_rates = accounts["promo_usage_rate"].values
    account_ids = accounts["account_id"].values

    # 1. Sample transaction counts per account
    tx_counts = np.maximum(1, rng.poisson(velocities * 12)).astype(int)
    total_tx = int(tx_counts.sum())
    log.info("Generating %d transactions (vectorised) ...", total_tx)

    # 2. Repeat per-account arrays to transaction level
    rep_account_ids = np.repeat(account_ids, tx_counts)
    rep_aovs = np.repeat(aovs, tx_counts)
    rep_refund_rates = np.repeat(refund_rates, tx_counts)
    rep_promo_rates = np.repeat(promo_rates, tx_counts)

    # 3. Sample transaction features
    timestamps_epoch = rng.uniform(start_epoch, end_epoch, total_tx)
    amounts = _positive(rng.normal(rep_aovs, rep_aovs * 0.3, total_tx)).round(2)
    is_refund = rng.random(total_tx) < rep_refund_rates
    used_promo = rng.random(total_tx) < rep_promo_rates

    # 4. Build timestamps as strings
    timestamps_str = pd.to_datetime(timestamps_epoch, unit="s").strftime("%Y-%m-%d %H:%M:%S")

    return pd.DataFrame(
        {
            "transaction_id": np.arange(total_tx),
            "account_id": rep_account_ids,
            "amount": amounts,
            "is_refund": is_refund,
            "used_promo": used_promo,
            "timestamp": timestamps_str,
        }
    )


# ---------------------------------------------------------------------------
# Shared-Identifier Edge Extraction
# ---------------------------------------------------------------------------

def _extract_edges(accounts: pd.DataFrame) -> pd.DataFrame:
    """
    For each shared-identifier column, find pairs of accounts that share a value
    and emit (account_a, account_b, edge_type) rows.

    Only emits edges where at least cfg.MIN_SHARED_TO_EDGE identifier(s) are shared.
    For speed, uses a groupby approach (O(n) per identifier type).
    """
    edge_records: list[dict] = []

    identifier_columns = {
        "device_id": "shared_device",
        "ip_id": "shared_ip",
        "address_id": "shared_address",
        "payment_id": "shared_payment",
    }

    for col, edge_type in identifier_columns.items():
        log.info("Extracting edges for identifier type: %s", edge_type)
        groups = accounts.groupby(col)["account_id"].apply(list)

        for identifier_val, accs in groups.items():
            if len(accs) < 2:
                continue
            # Emit all pairs within this group (capped to avoid explosion on
            # large legitimate groups like shared office IPs)
            if len(accs) > 50:
                accs = accs[:50]  # safety cap
            accs_arr = list(accs)
            for i in range(len(accs_arr)):
                for j in range(i + 1, len(accs_arr)):
                    edge_records.append(
                        {
                            "account_a": accs_arr[i],
                            "account_b": accs_arr[j],
                            "edge_type": edge_type,
                            "identifier_value": int(identifier_val),
                        }
                    )

    return pd.DataFrame(edge_records)


# ---------------------------------------------------------------------------
# Public Entry Point
# ---------------------------------------------------------------------------

def generate_dataset(output_dir: Path = cfg.OUTPUTS_DIR) -> None:
    """
    Full pipeline: generate accounts, inject rings, generate transactions,
    extract edges. Writes all CSV outputs to *output_dir*.
    """
    output_dir.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(cfg.RANDOM_SEED)

    log.info("Generating %d legitimate accounts ...", cfg.NUM_ACCOUNTS)
    accounts = _generate_legitimate_accounts(cfg.NUM_ACCOUNTS, rng)

    log.info("Injecting %d fraud rings ...", cfg.NUM_FRAUD_RINGS)
    accounts, ring_labels = _inject_fraud_rings(accounts, rng)

    log.info("Generating transactions ...")
    transactions = _generate_transactions(accounts, rng)

    log.info("Extracting shared-identifier edges ...")
    edges = _extract_edges(accounts)

    # --- Save outputs ---
    accounts.to_csv(cfg.ACCOUNTS_CSV, index=False)
    log.info("Saved accounts: %s  (%d rows)", cfg.ACCOUNTS_CSV, len(accounts))

    transactions.to_csv(cfg.TRANSACTIONS_CSV, index=False)
    log.info("Saved transactions: %s  (%d rows)", cfg.TRANSACTIONS_CSV, len(transactions))

    edges.to_csv(cfg.EDGES_RAW_CSV, index=False)
    log.info("Saved edges: %s  (%d rows)", cfg.EDGES_RAW_CSV, len(edges))

    ring_labels.to_csv(cfg.RING_LABELS_CSV, index=False)
    log.info("Saved ring labels: %s  (%d labeled accounts)", cfg.RING_LABELS_CSV, len(ring_labels))

    # Summary
    ring_accounts = accounts["is_fraud_ring"].sum()
    log.info(
        "Dataset summary: %d accounts (%d in fraud rings, %.1f%%), "
        "%d transactions, %d edges",
        len(accounts),
        ring_accounts,
        100.0 * ring_accounts / len(accounts),
        len(transactions),
        len(edges),
    )


if __name__ == "__main__":
    generate_dataset()

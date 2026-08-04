"""
Edge-case coverage test for the synthetic generator.

Generates a small deterministic dataset into a temp dir and asserts every
required edge case is actually present, so the "realistic edge cases" claim is
verifiable rather than aspirational.
"""
from __future__ import annotations
import os
import subprocess
import sys

import pandas as pd
import pytest

ROOT = os.path.join(os.path.dirname(__file__), "..")


@pytest.fixture(scope="module")
def synth():
    # generator writes to ../data/synthetic; generate a small deterministic set
    subprocess.run(
        [sys.executable, os.path.join(ROOT, "scripts", "generate_synthetic_data.py"),
         "--seed", "7", "--orders", "8000"],
        check=True, cwd=ROOT)
    d = os.path.join(ROOT, "data", "synthetic")
    return {f: pd.read_csv(os.path.join(d, f + ".csv"))
            for f in ["orders", "refunds", "customers", "order_items", "deliveries"]}


def test_refunds_all_labeled_simulated(synth):
    assert (synth["refunds"]["source"] == "SIMULATED").all()


def test_canceled_but_paid_exists(synth):
    o = synth["orders"]
    canceled_paid = o[(o.order_status == "canceled") & o.payment_approved_at.notna()]
    assert len(canceled_paid) > 0


def test_test_accounts_exist(synth):
    assert synth["customers"]["is_test_account"].sum() > 0


def test_failed_or_missing_payment_exists(synth):
    o = synth["orders"]
    assert o.payment_approved_at.isna().sum() > 0


def test_duplicate_order_ids_exist(synth):
    o = synth["orders"]
    assert o.order_id.duplicated().sum() > 0


def test_missing_delivery_ts_exists(synth):
    o = synth["orders"]
    delivered = o[o.order_status == "delivered"]
    assert delivered.delivered_at.isna().sum() > 0


def test_zero_or_negative_values_exist(synth):
    assert (synth["order_items"]["price"] <= 0).sum() > 0

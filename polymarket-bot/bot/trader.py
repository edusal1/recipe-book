"""Places orders. Paper mode only pretends; live mode signs real orders with your wallet."""
from __future__ import annotations

import os


class PaperTrader:
    mode = "paper"

    def buy(self, token_id: str, price: float, shares: float, tick: float, neg_risk: bool) -> str:
        return "paper"


class LiveTrader:
    mode = "live"

    def __init__(self, signature_type: int):
        # Imported here so paper mode works without the extra package installed.
        from py_clob_client.client import ClobClient

        key = os.environ.get("POLY_PRIVATE_KEY")
        funder = os.environ.get("POLY_FUNDER")
        if not key or not funder:
            raise SystemExit("Live mode needs POLY_PRIVATE_KEY and POLY_FUNDER in your .env file (see README).")
        self.client = ClobClient("https://clob.polymarket.com", key=key, chain_id=137,
                                 signature_type=signature_type, funder=funder)
        self.client.set_api_creds(self.client.create_or_derive_api_creds())

    def buy(self, token_id: str, price: float, shares: float, tick: float, neg_risk: bool) -> str:
        from py_clob_client.clob_types import OrderArgs, OrderType, PartialCreateOrderOptions
        from py_clob_client.order_builder.constants import BUY

        order = self.client.create_order(
            OrderArgs(token_id=token_id, price=price, size=shares, side=BUY),
            PartialCreateOrderOptions(tick_size=str(tick), neg_risk=neg_risk),
        )
        # Fill-and-kill: take what's there at our price right now, cancel the rest.
        resp = self.client.post_order(order, OrderType.FAK)
        if not resp or not resp.get("success"):
            raise RuntimeError(f"order rejected: {resp}")
        return resp.get("orderID", "")

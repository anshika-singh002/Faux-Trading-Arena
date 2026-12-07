import assert from "node:assert/strict";
import test from "node:test";
import { calculateTradeImpact, saleWouldProfit } from "../src/lib/trade-impact.ts";

const base = {
  quantity: 3,
  price: 100,
  currentPrice: 100,
  cashBalance: 10_000,
  heldQuantity: 2,
  costBasis: 180,
};

test("buy preview includes fees in cash, average cost, and unrealized P&L", () => {
  const impact = calculateTradeImpact({ ...base, side: "buy" });

  assert.equal(impact.total, 300);
  assert.equal(impact.fee, 0.3);
  assert.equal(impact.cashAfter, 9_699.7);
  assert.equal(impact.sharesAfter, 5);
  assert.equal(impact.averageCostAfter, 96.06);
  assert.equal(impact.unrealizedPnl, 19.7);
});

test("sell preview estimates net proceeds, realized P&L, and remaining shares", () => {
  const impact = calculateTradeImpact({
    ...base,
    side: "sell",
    quantity: 2,
    cashBalance: 1_000,
    heldQuantity: 5,
    costBasis: 450,
  });

  assert.equal(impact.total, 200);
  assert.equal(impact.fee, 0.2);
  assert.equal(impact.cashAfter, 1_199.8);
  assert.equal(impact.sharesAfter, 3);
  assert.equal(impact.realizedPnl, 19.8);
});

test("preview recalculates when quantity or live price changes", () => {
  const initial = calculateTradeImpact({ ...base, side: "buy" });
  const moreShares = calculateTradeImpact({ ...base, side: "buy", quantity: 4 });
  const changedQuote = calculateTradeImpact({ ...base, side: "buy", currentPrice: 105 });

  assert.notEqual(moreShares.total, initial.total);
  assert.notEqual(moreShares.cashAfter, initial.cashAfter);
  assert.notEqual(changedQuote.unrealizedPnl, initial.unrealizedPnl);
});

test("trade values use the backend's four-decimal price and cent rounding", () => {
  const impact = calculateTradeImpact({
    ...base,
    side: "buy",
    quantity: 1,
    price: 100.12345,
  });

  assert.equal(impact.price, 100.1235);
  assert.equal(impact.total, 100.13);
  assert.equal(impact.fee, 0.1);
});

test("preview flags insufficient cash, holdings, invalid quantity, and unavailable prices", () => {
  const insufficientCash = calculateTradeImpact({ ...base, side: "buy", cashBalance: 100 });
  const insufficientShares = calculateTradeImpact({ ...base, side: "sell", quantity: 3 });
  const invalidQuantity = calculateTradeImpact({ ...base, side: "buy", quantity: 0 });
  const unavailablePrice = calculateTradeImpact({ ...base, side: "buy", price: 0 });

  assert.equal(insufficientCash.insufficientCash, true);
  assert.equal(insufficientShares.insufficientShares, true);
  assert.equal(insufficientShares.realizedPnl, null);
  assert.equal(invalidQuantity.validQuantity, false);
  assert.equal(invalidQuantity.total, null);
  assert.equal(unavailablePrice.validPrice, false);
  assert.equal(unavailablePrice.total, null);
});

test("selling counts as a gain only after the fee and slippage are covered", () => {
  assert.equal(saleWouldProfit(2664.6, 2668.6), false);   // up today, but below the buying price
  assert.equal(saleWouldProfit(100.1, 100), false);       // above cost, but the sale costs eat the gain
  assert.equal(saleWouldProfit(101, 100), true);
  assert.equal(saleWouldProfit(101, 0), false);           // cost not known yet
});

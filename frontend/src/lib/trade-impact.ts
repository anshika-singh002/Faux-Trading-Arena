export type TradeSide = "buy" | "sell";

export interface TradeImpactInput {
  side: TradeSide;
  quantity: number;
  price: number;
  currentPrice: number;
  cashBalance: number;
  heldQuantity: number;
  costBasis: number;
}

export interface TradeImpact {
  quantity: number;
  price: number | null;
  validQuantity: boolean;
  validPrice: boolean;
  validPortfolio: boolean;
  total: number | null;
  fee: number | null;
  cashAfter: number | null;
  sharesAfter: number | null;
  averageCostAfter: number | null;
  unrealizedPnl: number | null;
  realizedPnl: number | null;
  insufficientCash: boolean;
  insufficientShares: boolean;
}

const FEE_RATE = 0.001;
const SLIPPAGE_RATE = 0.0005;   // a market sell fills this much below the quote
const MIN_ORDER_QUANTITY = 0.0001;
const MAX_ORDER_QUANTITY = 1_000_000_000;

function roundHalfUp(value: number, places: number): number {
  const scale = 10 ** places;
  const rounded = Math.round(Math.abs(value) * scale + Number.EPSILON * Math.abs(value) * scale);
  return Math.sign(value) * rounded / scale;
}

function roundTradeTotal(value: number, side: TradeSide): number {
  const scaled = value * 100;
  const tolerance = Number.EPSILON * Math.max(1, Math.abs(scaled)) * 2;
  return (side === "buy"
    ? Math.ceil(scaled - tolerance)
    : Math.floor(scaled + tolerance)) / 100;
}

/** Would a market sell now return more than the shares cost? `averageCost` includes the buy fee. */
export function saleWouldProfit(currentPrice: number, averageCost: number): boolean {
  return averageCost > 0 && currentPrice * (1 - SLIPPAGE_RATE) * (1 - FEE_RATE) > averageCost;
}

export function calculateTradeImpact(input: TradeImpactInput): TradeImpact {
  const quantity = Number.isFinite(input.quantity)
    ? roundHalfUp(input.quantity, 4)
    : 0;
  const validQuantity = Number.isFinite(input.quantity)
    && input.quantity > 0
    && input.quantity <= MAX_ORDER_QUANTITY
    && quantity >= MIN_ORDER_QUANTITY
    && quantity <= MAX_ORDER_QUANTITY;
  const roundedPrice = Number.isFinite(input.price) && input.price > 0
    ? roundHalfUp(input.price, 4)
    : 0;
  const validPrice = roundedPrice > 0
    && Number.isFinite(input.currentPrice) && input.currentPrice > 0;
  const validPortfolio = Number.isFinite(input.cashBalance) && input.cashBalance >= 0
    && Number.isFinite(input.heldQuantity) && input.heldQuantity >= 0
    && Number.isFinite(input.costBasis) && input.costBasis >= 0;

  const total = validQuantity && validPrice
    ? roundTradeTotal(roundedPrice * quantity, input.side)
    : null;
  const fee = total === null ? null : roundHalfUp(total * FEE_RATE, 2);
  const insufficientCash = input.side === "buy"
    && total !== null
    && fee !== null
    && validPortfolio
    && input.cashBalance < total + fee;
  const insufficientShares = input.side === "sell"
    && validQuantity
    && validPortfolio
    && input.heldQuantity < quantity;

  const cashAfter = total !== null && fee !== null && validPortfolio
    ? roundHalfUp(input.side === "buy"
      ? input.cashBalance - total - fee
      : input.cashBalance + total - fee, 2)
    : null;

  const sharesAfter = validQuantity && validPortfolio
    && (input.side === "buy" || !insufficientShares)
    ? roundHalfUp(input.side === "buy"
      ? input.heldQuantity + quantity
      : input.heldQuantity - quantity, 4)
    : null;

  let costRemoved: number | null = null;
  if (input.side === "sell" && !insufficientShares && validPortfolio && validQuantity) {
    costRemoved = quantity >= input.heldQuantity
      ? input.costBasis
      : roundHalfUp(input.costBasis * quantity / input.heldQuantity, 2);
  }

  const costBasisAfter = input.side === "buy" && total !== null && fee !== null && validPortfolio
    ? input.costBasis + total + fee
    : input.side === "sell" && costRemoved !== null
      ? input.costBasis - costRemoved
      : null;

  return {
    quantity,
    price: validPrice ? roundedPrice : null,
    validQuantity,
    validPrice,
    validPortfolio,
    total,
    fee,
    cashAfter,
    sharesAfter,
    averageCostAfter: input.side === "buy" && sharesAfter && costBasisAfter !== null
      ? roundHalfUp(costBasisAfter / sharesAfter, 8)
      : null,
    unrealizedPnl: input.side === "buy" && sharesAfter !== null && costBasisAfter !== null
      ? roundHalfUp(input.currentPrice * sharesAfter - costBasisAfter, 2)
      : null,
    realizedPnl: input.side === "sell" && total !== null && fee !== null && costRemoved !== null
      ? roundHalfUp(total - fee - costRemoved, 2)
      : null,
    insufficientCash,
    insufficientShares,
  };
}

export type ManualCategoryId =
  | "getting-started"
  | "market-trading"
  | "portfolio"
  | "advanced-features"
  | "ai-features"
  | "community-learning"
  | "account";

export type ManualIllustrationId =
  | "intro"
  | "auth"
  | "dashboard"
  | "market"
  | "stock-detail"
  | "buy-sell"
  | "order-types"
  | "orders-tx"
  | "portfolio"
  | "cash-balance"
  | "pnl"
  | "strategies"
  | "backtesting"
  | "advisor"
  | "risk-profiles"
  | "ai-insights"
  | "news-analysis"
  | "ai-coach"
  | "leaderboard"
  | "learn"
  | "profile"
  | "settings"
  | "faq"
  | "troubleshooting";

export interface ManualStep {
  title: string;
  description: string;
}

export interface ManualUiElement {
  label: string;
  role: string;
}

export interface ManualCallout {
  type: "tip" | "note" | "warning";
  title: string;
  text: string;
}

export interface ManualTopic {
  id: string;
  categoryId: ManualCategoryId;
  title: string;
  summary: string;
  readTime: string;
  routePath?: string;
  routeLabel?: string;
  illustrationId: ManualIllustrationId;
  overview: string;
  steps: ManualStep[];
  uiElements: ManualUiElement[];
  callouts: ManualCallout[];
  relatedIds: string[];
  keywords: string[];
}

export interface ManualCategory {
  id: ManualCategoryId;
  title: string;
  description: string;
  iconName:
    | "Compass"
    | "TrendingUp"
    | "Briefcase"
    | "FlaskConical"
    | "Cpu"
    | "Trophy"
    | "User";
}

export const MANUAL_CATEGORIES: ManualCategory[] = [
  {
    id: "getting-started",
    title: "Getting Started",
    description: "Platform purpose, account setup, demo access, and navigating your dashboard.",
    iconName: "Compass",
  },
  {
    id: "market-trading",
    title: "Market & Trading",
    description: "Browse 51 Indian stocks, inspect charts, and place market or limit orders.",
    iconName: "TrendingUp",
  },
  {
    id: "portfolio",
    title: "Portfolio",
    description: "Track open positions, reserved vs. available cash, and realized/unrealized P&L.",
    iconName: "Briefcase",
  },
  {
    id: "advanced-features",
    title: "Advanced Features",
    description: "Build rule-based strategies, run historical backtests, and optimize allocations.",
    iconName: "FlaskConical",
  },
  {
    id: "ai-features",
    title: "AI Features",
    description: "Explore XGBoost signals, risk forecasts, market news sentiment, and the AI Coach.",
    iconName: "Cpu",
  },
  {
    id: "community-learning",
    title: "Community & Learning",
    description: "Compare returns on the leaderboard and complete interactive trading lessons.",
    iconName: "Trophy",
  },
  {
    id: "account",
    title: "Account",
    description: "Manage your profile, password, portfolio reset, FAQs, and troubleshooting.",
    iconName: "User",
  },
];

export const MANUAL_TOPICS: ManualTopic[] = [
  // ─── GETTING STARTED ──────────────────────────────────────────────────────
  {
    id: "introduction",
    categoryId: "getting-started",
    title: "Introduction",
    summary: "What Faux Trading Arena is, how virtual funds work, and how to move around the app.",
    readTime: "2 min",
    routePath: "/dashboard",
    routeLabel: "Go to Dashboard",
    illustrationId: "intro",
    overview:
      "Faux Trading Arena is an educational virtual stock trading simulator focused on Indian equities (Nifty 50 stocks plus Aditya Birla Capital). Every user begins with ₹1,00,00,000 (₹1 crore) in virtual funds so you can practice placing orders, building rule-based strategies, backtesting on historical prices, and exploring risk and AI tools without risking real money.",
    steps: [
      {
        title: "Use the left Sidebar (desktop) or bottom bar (mobile)",
        description:
          "Navigate between Dashboard, Market, Portfolio, Orders, Transactions, Trading (Strategies, Backtesting), AI (Advisor, AI Insights, News Analysis, AI Coach), Community (Leaderboard), and Account (Profile, Learn, User Manual).",
      },
      {
        title: "Check the TopBar & live ticker strip",
        description:
          "The scrolling strip at the top shows 10 featured stocks. Below it, the TopBar lets you search any stock with ⌘K / Ctrl+K, check whether the NSE market is open or closed, and open the Bell notifications menu.",
      },
      {
        title: "Monitor your Virtual Cash",
        description:
          "Your current available virtual cash is always visible near the bottom of the left Sidebar under Virtual Cash.",
      },
      {
        title: "Practice safely with zero real money",
        description:
          "All balances, orders, and profits or losses are simulated. No bank account, demat account, or real capital is ever connected.",
      },
    ],
    uiElements: [
      { label: "Search stocks… (⌘K)", role: "Opens the quick stock search modal from any page to jump straight to a symbol." },
      { label: "Market Open / Closed badge", role: "Shows current NSE session status and whether live/last-close prices are active (IST)." },
      { label: "Bell icon (Notifications)", role: "Displays alerts for filled orders and cancelled limit orders, with a Mark all read button." },
      { label: "Virtual Cash (Sidebar)", role: "Shows your unreserved virtual rupee balance updated after trades." },
    ],
    callouts: [
      {
        type: "note",
        title: "Virtual money only",
        text: "Faux Trading Arena uses virtual funds (₹1 crore starting cash) strictly for learning and simulation. Nothing in the app constitutes financial or investment advice.",
      },
      {
        type: "tip",
        title: "Quick keyboard shortcut",
        text: "Press Ctrl+K (Windows/Linux) or ⌘K (Mac) anywhere inside the app to search stocks by name, symbol, or sector.",
      },
    ],
    relatedIds: ["registration-and-login", "dashboard-overview", "exploring-the-stock-market"],
    keywords: ["intro", "welcome", "overview", "virtual", "crore", "navigation", "topbar", "sidebar", "shortcut"],
  },
  {
    id: "registration-and-login",
    categoryId: "getting-started",
    title: "Registration and Login",
    summary: "Create a personal account, try the instant demo account, or reset a forgotten password.",
    readTime: "2 min",
    illustrationId: "auth",
    overview:
      "Your trades, portfolio holdings, strategies, and AI Coach history are tied to your account. You can register a dedicated free account with ₹1,00,00,000 in starting virtual balance, or test the app immediately using the shared demo account.",
    steps: [
      {
        title: "Create a new account on the Register page",
        description:
          "Open Sign up free from the Login page. Enter your First Name (1–50 characters), Username (3–30 characters using letters, numbers, and underscores), Email, and Password (8–72 characters).",
      },
      {
        title: "Confirm the virtual-funds acknowledgement",
        description:
          "Tick the checkbox \"I understand Faux Trading uses virtual funds only. No real money is involved.\" and click Create account.",
      },
      {
        title: "Sign in to an existing account",
        description:
          "On the Login page, enter your Email and Password (use the eye icon to toggle visibility) and click Sign in to open your Dashboard.",
      },
      {
        title: "Or try the Demo account",
        description:
          "Click Continue with demo account on the Login page to enter right away without filling out a registration form.",
      },
      {
        title: "Recover a forgotten password",
        description:
          "Click Forgot password? on the Login page, enter your email, and click Request reset. The token is emailed to you; an address with no account gets an email saying so (if the server has no email set up, ask its administrator). Enter it on the Reset Password page.",
      },
    ],
    uiElements: [
      { label: "Create account", role: "Validates inputs and creates your personal virtual portfolio with ₹1,00,00,000 cash." },
      { label: "Sign in", role: "Authenticates with email and password and stores your session token." },
      { label: "Continue with demo account", role: "Logs into the shared demo workspace for quick exploration." },
      { label: "Forgot password?", role: "Requests a password reset to regain access to your account." },
    ],
    callouts: [
      {
        type: "warning",
        title: "Shared demo account behavior",
        text: "Because the demo account is shared, AI Coach conversations in demo mode are never saved to history. Create your own account if you want private holdings, strategies, and saved coach history.",
      },
      {
        type: "tip",
        title: "Sign out safely",
        text: "Use the Sign out button at the bottom of the Sidebar whenever you finish a session on a shared device.",
      },
    ],
    relatedIds: ["introduction", "dashboard-overview", "user-profile", "settings"],
    keywords: ["register", "signup", "login", "demo", "password", "forgot", "reset", "token", "account"],
  },
  {
    id: "dashboard-overview",
    categoryId: "getting-started",
    title: "Dashboard Overview",
    summary: "Understand your Portfolio Value, Performance chart, Holdings, AI Sell Signals, and Risk Alerts.",
    readTime: "3 min",
    routePath: "/dashboard",
    routeLabel: "Open Dashboard",
    illustrationId: "dashboard",
    overview:
      "The Dashboard gives you a live snapshot of your virtual portfolio every 30 seconds. It brings together your headline valuation metrics, 90-day performance curve, current holdings, risk checks, recent trades, market indices, and quick navigation links.",
    steps: [
      {
        title: "Check the three headline stat tiles",
        description:
          "At the top, review Portfolio Value (with available cash shown underneath), Total Return (absolute rupees and all-time percentage), and Unrealized P&L (with your open position count).",
      },
      {
        title: "Inspect the Performance chart and Holdings",
        description:
          "The Performance card plots your historical daily portfolio value. Below it, Holdings lists each owned stock with share count, current price, market value, and unrealized P&L. Click any stock symbol to open its detail and trade page.",
      },
      {
        title: "Watch for AI Sell Signals and Portfolio Risk Alert",
        description:
          "If you hold stocks that XGBoost Model 1 classifies as DOWN, an AI Sell Signals card appears with a quick Sell → link. Below Recent Trades, the Portfolio Risk Alert card highlights risky or concentrated holdings—or shows \"Portfolio looks healthy\" when none are flagged.",
      },
      {
        title: "Use Indices and Quick Actions on the right",
        description:
          "Check benchmark indices (such as NIFTY 50) and use Quick Actions (Browse stocks, View AI signals, Read market news) to jump directly to key workflows.",
      },
    ],
    uiElements: [
      { label: "Portfolio Value / Total Return / Unrealized P&L", role: "Top summary tiles updated every 30 seconds from live market prices." },
      { label: "View all links", role: "Open the full Portfolio page or Transactions history page." },
      { label: "AI Sell Signals (Sell →)", role: "Appears conditionally when a held stock is flagged bearish by Model 1; links to its trade page." },
      { label: "Portfolio Risk Alert", role: "Summarizes rules-based concentration or trend risks across your open holdings." },
    ],
    callouts: [
      {
        type: "note",
        title: "Signals are informational",
        text: "AI Sell Signals on the Dashboard come from Model 1 (a weak short-term technical signal). Always verify on the stock page and treat predictions as educational, not financial advice.",
      },
    ],
    relatedIds: ["introduction", "understanding-portfolio-holdings", "ai-insights-and-predictions"],
    keywords: ["dashboard", "home", "indices", "quick actions", "sell signals", "risk alert", "recent trades"],
  },

  // ─── MARKET & TRADING ─────────────────────────────────────────────────────
  {
    id: "exploring-the-stock-market",
    categoryId: "market-trading",
    title: "Exploring the Stock Market",
    summary: "Search and filter the 51 Indian stocks, compare 52-week ranges, risk labels, and watchlists.",
    readTime: "3 min",
    routePath: "/market",
    routeLabel: "Open Market",
    illustrationId: "market",
    overview:
      "The Market page displays major index cards at the top and a live table of the 51 supported NSE equities (the Nifty 50 constituents plus Aditya Birla Capital). You can filter by name, symbol, or sector and save favorites to your personal watchlist.",
    steps: [
      {
        title: "Review the market header and index cards",
        description:
          "The subtitle displays today's date, whether the market is open or closed, and how many tracked stocks are up versus down. Above the table, index cards show live index values and daily percentage changes.",
      },
      {
        title: "Search or filter by sector",
        description:
          "Type a symbol or company name into Search symbol or company…, or click a sector pill (such as All, Banking, IT, Energy, FMCG) to narrow down the table.",
      },
      {
        title: "Read Price, 52W Range, and Risk columns",
        description:
          "Each row shows current Price, Today's change (% and ₹), Volume, Market Cap, a visual 52W Range slider marker between the 52-week low and high, and a rules-based Risk badge (hover for exact reasons).",
      },
      {
        title: "Star to Watchlist or click Trade",
        description:
          "Click the eye icon in the Action column to toggle a stock in your Watchlist, or click the stock name / Trade button to open its detail and order ticket.",
      },
    ],
    uiElements: [
      { label: "Search symbol or company…", role: "Filters the stock table in real time by ticker or company name." },
      { label: "Sector pills", role: "One-click filter buttons generated from all available stock sectors." },
      { label: "Eye icon (Watchlist)", role: "Toggles local watchlist highlighting for quick tracking." },
      { label: "Trade button", role: "Navigates to /market/[symbol] to view charts and place buy or sell orders." },
    ],
    callouts: [
      {
        type: "tip",
        title: "Hover over the Risk column",
        text: "Hovering over a stock's Risk label displays a tooltip explaining the specific price-history flags (such as sharp recent run-ups or downtrends).",
      },
      {
        type: "note",
        title: "Price feed timing",
        text: "Quotes are fetched from Yahoo Finance and can be delayed by a few minutes. If the feed is offline, prices show as unavailable rather than invented.",
      },
    ],
    relatedIds: ["viewing-stock-details", "buying-stocks", "introduction"],
    keywords: ["market", "nse", "nifty", "stocks", "sector", "watchlist", "52w", "volume", "search", "risk"],
  },
  {
    id: "viewing-stock-details",
    categoryId: "market-trading",
    title: "Viewing Stock Details",
    summary: "Read interactive Line and Candlestick charts, Key Statistics, and stock-level XGBoost signals.",
    readTime: "3 min",
    routePath: "/market/RELIANCE",
    routeLabel: "Example: RELIANCE",
    illustrationId: "stock-detail",
    overview:
      "Clicking any stock from Market, Dashboard, or Search opens its dedicated detail page (/market/[symbol]). The left column combines an interactive price & volume chart, fundamental/intraday Key Statistics, and an XGBoost AI Prediction card (for the 10 AI-covered stocks); the right column holds the sticky Trade panel.",
    steps: [
      {
        title: "Check the asset header",
        description:
          "View the ticker symbol, NSE · INR label, current price in ₹, and today's rupee and percentage change.",
      },
      {
        title: "Switch timeframes and chart modes",
        description:
          "Above the chart, select a timeframe from 1D, 1W, 1M, 3M, 6M, 1Y, or 5Y. Use the Line / Candle toggle on the right to switch between an area line chart and OHLC candlesticks with volume bars.",
      },
      {
        title: "Inspect exact prices with the crosshair",
        description:
          "Move your cursor or finger across the chart to inspect historical prices in the floating top-left tooltip.",
      },
      {
        title: "Review Key Statistics and XGBoost AI Prediction",
        description:
          "Scroll down to check Open, High, Low, Prev. Close, Volume, Avg. Volume, Market Cap, P/E Ratio, EPS, and 52W High. For the 10 AI-covered stocks, an XGBoost AI Prediction panel also displays the 5-day direction, held-out Model Accuracy, ROC-AUC, and UP/DOWN probability bar.",
      },
    ],
    uiElements: [
      { label: "1D / 1W / 1M / 3M / 6M / 1Y / 5Y", role: "Loads historical OHLCV candles for the selected time window." },
      { label: "Line / Candle toggle", role: "Switches between closing-price area view and green/red candlestick bars." },
      { label: "Key Statistics card", role: "Shows intraday price levels, volume metrics, valuation ratios, and 52-week high." },
      { label: "XGBoost AI Prediction", role: "Shown for 10 covered stocks; other stocks show a note that live prices and risk checks still apply." },
    ],
    callouts: [
      {
        type: "note",
        title: "10 AI-covered stocks",
        text: "The XGBoost models cover SBIN, TCS, INFY, RELIANCE, HDFCBANK, ICICIBANK, ITC, LT, BHARTIARTL, and ABCAPITAL. The other 41 stocks still provide full charts, stats, risk checks, and trading.",
      },
    ],
    relatedIds: ["exploring-the-stock-market", "buying-stocks", "ai-insights-and-predictions"],
    keywords: ["chart", "candlestick", "candle", "line", "timeframe", "ohlcv", "key statistics", "pe", "eps", "volume"],
  },
  {
    id: "buying-stocks",
    categoryId: "market-trading",
    title: "Buying Stocks",
    summary: "Step-by-step guide to placing a virtual buy order, reviewing trade impact, and handling risk warnings.",
    readTime: "3 min",
    routePath: "/market",
    routeLabel: "Choose a Stock to Buy",
    illustrationId: "buy-sell",
    overview:
      "You buy stocks using the Trade panel on the right side of any Stock Detail page. Every buy validates your virtual cash balance on the server, estimates the 0.1% trading fee, and checks price-history risk before execution.",
    steps: [
      {
        title: "Open a stock and select BUY",
        description:
          "Go to Market, click Trade on any stock, and ensure the green BUY tab is active at the top of the Trade panel.",
      },
      {
        title: "Choose Order Type and Shares",
        description:
          "Pick market or limit under Order Type. Enter the number of Shares (or use the - / + buttons; fractional quantities down to 0.0001 are supported). If you chose limit, enter your Limit Price (₹).",
      },
      {
        title: "Review the Trade impact estimate",
        description:
          "Inspect the live estimate box: Estimated purchase cost (incl. fee), Estimated fee (0.1%), Cash before trade, Cash after purchase, Shares held after purchase, and Updated average buying price. If cash is insufficient, an inline warning appears and the button stays disabled.",
      },
      {
        title: "Click Review Buy → and handle any Risk Warning Modal",
        description:
          "If Model 1 signals DOWN, the stock's price history shows medium/high risk, or live risk data is unavailable, a warning popup explains why. Click Cancel to abort or Buy anyway to continue to confirmation.",
      },
      {
        title: "Confirm your virtual order",
        description:
          "On the Confirm order screen, check Total Cost and click Confirm Buy. Market orders fill immediately (with simulated slippage); open limit orders reserve the required cash until filled or cancelled.",
      },
    ],
    uiElements: [
      { label: "BUY toggle", role: "Switches the order ticket into purchase mode." },
      { label: "Shares (- / +)", role: "Sets share quantity; supports decimals (0.0001 to 1,000,000,000)." },
      { label: "Trade impact estimate", role: "Previews estimated 0.1% fee, cash remaining, new share count, and updated average cost." },
      { label: "Review Buy → / Confirm Buy", role: "Two-step confirmation preventing accidental orders; shows final total before submission." },
    ],
    callouts: [
      {
        type: "warning",
        title: "Slippage & fees on execution",
        text: "All trades charge a 0.1% fee. Market orders also include simulated slippage (0.05% default) against the trader, so your exact fill price can differ slightly from the displayed quote.",
      },
    ],
    relatedIds: ["selling-stocks", "market-orders-vs-limit-orders", "understanding-orders-and-transactions"],
    keywords: ["buy", "purchase", "shares", "fee", "risk warning", "confirm buy", "trade impact"],
  },
  {
    id: "selling-stocks",
    categoryId: "market-trading",
    title: "Selling Stocks",
    summary: "Close or trim open positions, preview realized P&L, and avoid common limit-sell mistakes.",
    readTime: "3 min",
    routePath: "/portfolio",
    routeLabel: "View Holdings to Sell",
    illustrationId: "buy-sell",
    overview:
      "You can sell any stock you currently hold by opening its Stock Detail page (for example by clicking the symbol in Portfolio or Dashboard) and switching the Trade panel to SELL.",
    steps: [
      {
        title: "Navigate to the stock you hold and select SELL",
        description:
          "Click any position in your Portfolio or Dashboard (or open it from Market), then click the red SELL button at the top of the Trade panel.",
      },
      {
        title: "Check Your Position and set Shares",
        description:
          "The panel displays Your Position (shares held and average buying price). Enter how many shares you want to sell. Trying to sell more shares than you hold triggers an inline error and disables submission.",
      },
      {
        title: "Review estimated proceeds and Realized P&L",
        description:
          "In Trade impact estimate, check Estimated sale proceeds (after fee), Original average buying price, Est. realized P&L on sale, Shares remaining after sale, and Cash after sale.",
      },
      {
        title: "Click Review Sell → and Confirm Sell",
        description:
          "Review the Confirm order summary showing You Receive (after 0.1% fee) and click Confirm Sell. Filled market sells immediately credit your virtual cash and record your realized P&L.",
      },
    ],
    uiElements: [
      { label: "SELL toggle", role: "Switches the Trade panel to sell mode." },
      { label: "Your Position box", role: "Shows your held share count and average cost basis for that symbol." },
      { label: "Consider selling hint", role: "Appears in green when you hold the stock and it is trading up today." },
      { label: "Review Sell → / Confirm Sell", role: "Opens the confirmation screen and submits the sell order to the server." },
    ],
    callouts: [
      {
        type: "warning",
        title: "A sell limit is NOT a stop-loss",
        text: "A sell limit order fills when the market price is AT OR ABOVE your limit price. If you enter a limit price below the current price, it will fill immediately at the current market price rather than waiting for a drop. The UI warns you before confirming if this applies.",
      },
    ],
    relatedIds: ["buying-stocks", "market-orders-vs-limit-orders", "profit-and-loss"],
    keywords: ["sell", "close position", "realized pnl", "proceeds", "stop loss", "confirm sell"],
  },
  {
    id: "market-orders-vs-limit-orders",
    categoryId: "market-trading",
    title: "Market Orders vs Limit Orders",
    summary: "Compare immediate market execution with price-targeted limit orders and cash/share reservation.",
    readTime: "3 min",
    routePath: "/orders",
    routeLabel: "Open Orders",
    illustrationId: "order-types",
    overview:
      "Faux Trading Arena supports two order types: Market orders and Limit orders. Understanding when each fills—and how limit orders reserve cash or shares—helps you manage entries and exits accurately.",
    steps: [
      {
        title: "Use a Market order for immediate execution",
        description:
          "Select market under Order Type when you want to buy or sell right away at the current available price. Market orders fill immediately upon confirmation (with simulated slippage against you and a 0.1% fee).",
      },
      {
        title: "Use a Limit order to set a target price",
        description:
          "Select limit and enter your Limit Price (₹). A Buy Limit only fills when the market price is at or below your limit; a Sell Limit only fills when the price is at or above your limit.",
      },
      {
        title: "Watch the immediate-fill alert",
        description:
          "If your Buy Limit is ≥ current price, or your Sell Limit is ≤ current price, an amber warning informs you that the order will fill almost immediately.",
      },
      {
        title: "Understand cash & share reservation for open limits",
        description:
          "While a Buy Limit stays open, the required virtual cash is reserved and deducted from your available Virtual Cash. While a Sell Limit stays open, those shares are reserved so they cannot be double-sold. Cancelling an open order releases the reservation.",
      },
    ],
    uiElements: [
      { label: "Order Type: market / limit", role: "Toggles between immediate market execution and target-price limit placement." },
      { label: "Limit Price (₹)", role: "Appears only when limit is selected; specifies your maximum buy or minimum sell price." },
      { label: "Background Order Matcher", role: "Periodically checks open limit orders against live market prices and fills them when conditions are met." },
    ],
    callouts: [
      {
        type: "tip",
        title: "Test both order types",
        text: "Try placing a Buy Limit slightly below the current price, then check the Orders page to see it listed under Open with a Cancel button.",
      },
      {
        type: "note",
        title: "Market hours configuration",
        text: "When the backend's market-hours enforcement is enabled, market orders placed outside NSE trading hours are refused; by default in learning mode, you can practice orders anytime.",
      },
    ],
    relatedIds: ["buying-stocks", "selling-stocks", "understanding-orders-and-transactions"],
    keywords: ["market order", "limit order", "slippage", "reserve", "matcher", "stop loss", "fill"],
  },
  {
    id: "understanding-orders-and-transactions",
    categoryId: "market-trading",
    title: "Understanding Orders and Transactions",
    summary: "Track open, filled, and cancelled orders, cancel pending limits, and inspect filled trade fees and P&L.",
    readTime: "3 min",
    routePath: "/orders",
    routeLabel: "Open Orders",
    illustrationId: "orders-tx",
    overview:
      "Orders and Transactions serve two distinct purposes: the Orders page tracks every order request (including pending and cancelled limit orders), while the Transactions page is your permanent ledger of executed fills, fees, and realized P&L.",
    steps: [
      {
        title: "Filter orders by status on the Orders page",
        description:
          "Open Orders from the Sidebar and use the tabs—All, Open, Filled, Cancelled—to view order requests, side (BUY/SELL), type, quantity, Limit price (or MKT), Fill Price, Total, Status badge, and Date.",
      },
      {
        title: "Cancel an open limit order",
        description:
          "For any order with status Open, click Cancel on the right side of the row and confirm the dialog. Any reserved cash or shares are immediately returned to your account.",
      },
      {
        title: "Start a new order quickly",
        description:
          "Use the + New Order button at the top-right of Orders to jump back to the Market page, or click any Stock symbol in the table to open that stock directly.",
      },
      {
        title: "Audit executed fills on the Transactions page",
        description:
          "Open Transactions from the Sidebar to view every filled trade with exact execution Price, Fees paid, Total value, and Realized P&L (shown for sells).",
      },
    ],
    uiElements: [
      { label: "All / Open / Filled / Cancelled tabs", role: "Filters orders by lifecycle state and shows badge counts for each status." },
      { label: "Cancel button (Orders)", role: "Cancels a pending open limit order and unlocks reserved cash or shares." },
      { label: "Refresh button", role: "Reloads latest order or transaction records from the server." },
      { label: "P&L column (Transactions)", role: "Displays realized profit or loss in ₹ for completed sell executions." },
    ],
    callouts: [
      {
        type: "note",
        title: "Order vs. Transaction",
        text: "An open or cancelled limit order appears on Orders, never on Transactions. Only orders that actually executed appear as Transactions.",
      },
    ],
    relatedIds: ["market-orders-vs-limit-orders", "cash-balance", "profit-and-loss"],
    keywords: ["orders", "transactions", "cancel", "open", "filled", "cancelled", "fees", "history", "ledger"],
  },

  // ─── PORTFOLIO ────────────────────────────────────────────────────────────
  {
    id: "understanding-portfolio-holdings",
    categoryId: "portfolio",
    title: "Understanding Portfolio Holdings",
    summary: "Analyze your holdings table, average cost, current value, portfolio weights, and risk alerts.",
    readTime: "3 min",
    routePath: "/portfolio",
    routeLabel: "Open Portfolio",
    illustrationId: "portfolio",
    overview:
      "The Portfolio page gives you a complete breakdown of your virtual net worth: a 4-tile summary strip, a 90-day performance chart, an optional risk alert banner, and a detailed Holdings table showing exact position sizes and weights.",
    steps: [
      {
        title: "Review the summary strip",
        description:
          "At the top of Portfolio, check Total Value (cash + market value of positions), Total Return, Unrealized P&L, and available Cash.",
      },
      {
        title: "Check Risk Alerts if shown",
        description:
          "When any holding has medium or high risk in recent price history (for example, an overheated run-up or falling trend), an amber Risk alert banner summarizes which positions need attention.",
      },
      {
        title: "Read the Holdings table",
        description:
          "Each row shows Stock symbol, Qty (shares owned), Avg Cost (weighted average purchase price), Current live price, market Value, unrealized P&L (₹ and %), and Alloc. (% weight in your portfolio).",
      },
      {
        title: "Use Refresh and footer totals",
        description:
          "Click Refresh in the top-right to fetch fresh server valuations. At the bottom of the page, check Realized P&L and total Invested capital.",
      },
    ],
    uiElements: [
      { label: "Summary strip", role: "Displays Total Value, Total Return, Unrealized P&L, and Cash side by side." },
      { label: "Performance (90 days)", role: "Plots daily historical portfolio snapshots recorded by the backend." },
      { label: "Alloc. column", role: "Shows each holding's percentage weight so you can spot over-concentration." },
      { label: "Refresh button", role: "Re-queries live portfolio calculations from the backend." },
    ],
    callouts: [
      {
        type: "tip",
        title: "Click any holding row",
        text: "Clicking a stock symbol in Holdings takes you directly to /market/[symbol] so you can inspect its chart or buy/sell shares.",
      },
    ],
    relatedIds: ["cash-balance", "profit-and-loss", "dashboard-overview"],
    keywords: ["portfolio", "holdings", "allocation", "weight", "avg cost", "performance", "risk alert"],
  },
  {
    id: "cash-balance",
    categoryId: "portfolio",
    title: "Cash Balance",
    summary: "Learn how starting cash, buy costs, sell proceeds, and open limit order reservations affect Virtual Cash.",
    readTime: "2 min",
    routePath: "/portfolio",
    routeLabel: "Check Cash Balance",
    illustrationId: "cash-balance",
    overview:
      "Every account starts with ₹1,00,00,000 (₹1 crore) in virtual cash. Behind the scenes, all balances, prices, and fees are stored using exact scaled integer arithmetic on the server so rounding drift never occurs.",
    steps: [
      {
        title: "Spot your available cash anywhere",
        description:
          "Your Virtual Cash appears in the Sidebar footer, in the Portfolio summary strip (Cash), on Dashboard (under Portfolio Value), and inside the Trade panel (Cash before trade).",
      },
      {
        title: "See how buys and sells update cash",
        description:
          "When a buy executes, Cost + 0.1% fee is deducted from your cash. When a sell executes, Proceeds − 0.1% fee is added to your cash.",
      },
      {
        title: "Account for open buy limit orders",
        description:
          "Placing a Buy Limit reserves the order's estimated cash + fee immediately, reducing your available cash even before the order fills. Cancelling the open order on the Orders page releases that cash back.",
      },
    ],
    uiElements: [
      { label: "Virtual Cash (Sidebar)", role: "Displays your current spendable cash balance." },
      { label: "Cash before trade / Cash after purchase", role: "Live preview inside the Trade panel showing how a new order impacts available cash." },
      { label: "Open Orders (Cancel)", role: "Reclaims virtual cash locked in unfilled Buy Limit orders." },
    ],
    callouts: [
      {
        type: "note",
        title: "Why can't I spend all my Total Value?",
        text: "Total Value equals Cash + Market Value of your holdings (plus any cash reserved in open buy limit orders). Only unreserved Cash can be used for new purchases.",
      },
    ],
    relatedIds: ["understanding-portfolio-holdings", "market-orders-vs-limit-orders", "profit-and-loss"],
    keywords: ["cash", "balance", "virtual cash", "reserved", "crore", "money", "buying power"],
  },
  {
    id: "profit-and-loss",
    categoryId: "portfolio",
    title: "Profit and Loss",
    summary: "Distinguish between Unrealized P&L, Realized P&L, and Total Return (including fees).",
    readTime: "2 min",
    routePath: "/portfolio",
    routeLabel: "View P&L in Portfolio",
    illustrationId: "pnl",
    overview:
      "Faux Trading Arena tracks both paper gains/losses on open positions (Unrealized P&L) and locked-in gains/losses from completed sales (Realized P&L), as well as your overall return relative to your starting ₹1 crore balance.",
    steps: [
      {
        title: "Read Unrealized P&L",
        description:
          "Unrealized P&L compares the current live market value of your open shares against their weighted average cost basis. It changes in real time as stock prices move.",
      },
      {
        title: "Read Realized P&L",
        description:
          "Realized P&L is locked in only when you sell shares. You can view per-trade Realized P&L in the P&L column on Transactions and your cumulative Realized P&L at the bottom of the Portfolio page.",
      },
      {
        title: "Check Total Return",
        description:
          "Total Return compares your current Total Value (cash + holdings) against your initial ₹1,00,00,000 starting capital, automatically reflecting all trading fees paid.",
      },
    ],
    uiElements: [
      { label: "Total Return tile", role: "Shows overall net gain or loss in ₹ and % since account creation or last portfolio reset." },
      { label: "Unrealized tile & Holdings P&L", role: "Shows open-position paper profit/loss at current prices." },
      { label: "Transactions P&L column", role: "Shows realized gain or loss locked in on each sell trade." },
    ],
    callouts: [
      {
        type: "tip",
        title: "Fees count toward return",
        text: "Every filled buy and sell includes a 0.1% fee. Even if you sell at the exact same price you bought, your net realized return will reflect the two fees.",
      },
    ],
    relatedIds: ["understanding-portfolio-holdings", "selling-stocks", "understanding-orders-and-transactions"],
    keywords: ["pnl", "profit", "loss", "unrealized", "realized", "total return", "avg cost", "fees"],
  },

  // ─── ADVANCED FEATURES ────────────────────────────────────────────────────
  {
    id: "trading-strategies",
    categoryId: "advanced-features",
    title: "Trading Strategies",
    summary: "Create rule-based WHEN/THEN strategies using technical indicators and position sizing.",
    readTime: "3 min",
    routePath: "/strategies",
    routeLabel: "Open Strategies",
    illustrationId: "strategies",
    overview:
      "The Strategies page lets you design, save, and manage automated rule-based trading logic without writing code. Strategies are evaluated against historical market data on the Backtesting page.",
    steps: [
      {
        title: "Open Strategy Builder",
        description:
          "Click Strategies in the Sidebar, then click + New Strategy in the top right.",
      },
      {
        title: "Name your strategy and pick an Asset Symbol",
        description:
          "Enter a Strategy Name (e.g., \"My MA Crossover\"), choose a default Asset Symbol from the dropdown, and optionally add a Description.",
      },
      {
        title: "Build WHEN / THEN rules",
        description:
          "Each rule has a WHEN condition (Indicator + Operator + target Indicator or numeric value—click toggle type to switch between comparing against another indicator like 50-Day SMA or a number like 30) and a THEN action (BUY or SELL with position size as % of portfolio, % of cash, or fixed amount (₹)).",
      },
      {
        title: "Add multiple rules and save",
        description:
          "Click + Add Rule to combine entry and exit rules (e.g., buy when RSI (14) is less than 30, sell when RSI (14) is greater than 70), then click Save Strategy.",
      },
      {
        title: "Manage or test saved strategies",
        description:
          "In the strategy list, click Backtest on any card to jump to the Backtesting page, or Delete to remove a strategy.",
      },
    ],
    uiElements: [
      { label: "+ New Strategy", role: "Switches from your saved strategy list to the interactive Strategy Builder." },
      { label: "Indicators dropdown", role: "Supports Price, 20/50/200-Day SMA, 12/26-Day EMA, RSI (14), MACD, Volume, Bollinger Upper/Lower." },
      { label: "Operators dropdown", role: "Supports crosses above, crosses below, is greater than, is less than, and equals." },
      { label: "toggle type", role: "Switches the rule comparison target between another technical indicator and a fixed numeric threshold." },
    ],
    callouts: [
      {
        type: "note",
        title: "Strategies are for backtesting",
        text: "Saved strategies do not auto-trade your live virtual portfolio; they are tested historically in Backtesting.",
      },
    ],
    relatedIds: ["backtesting", "viewing-stock-details", "learning-modules"],
    keywords: ["strategy", "strategies", "rules", "sma", "ema", "rsi", "macd", "bollinger", "crossover", "builder"],
  },
  {
    id: "backtesting",
    categoryId: "advanced-features",
    title: "Backtesting",
    summary: "Simulate any saved strategy on historical NSE prices with fees, slippage, and benchmark comparison.",
    readTime: "3 min",
    routePath: "/backtesting",
    routeLabel: "Open Backtesting",
    illustrationId: "backtesting",
    overview:
      "Backtesting replays your saved strategies against real historical NSE OHLCV prices from Yahoo Finance. Signals are evaluated at market close and executed at the next trading day's open to avoid look-ahead bias.",
    steps: [
      {
        title: "Select Strategy, Symbol, and Date Range",
        description:
          "Open Backtesting, choose one of your saved strategies from the Strategy dropdown, select any Symbol (you can test a strategy on any stock), and set Start Date and End Date.",
      },
      {
        title: "Configure capital, friction, and benchmark",
        description:
          "Adjust Starting Capital (₹) (default ₹10,00,000), Fees (%) (default 0.1%), Slippage (%) (default 0.05%), and Benchmark (NIFTY 50, NIFTY Bank, or SENSEX).",
      },
      {
        title: "Click Run Backtest",
        description:
          "Click Run Backtest and wait while the backend fetches historical prices and simulates day-by-day signals.",
      },
      {
        title: "Analyze the 12 KPIs, Portfolio Value chart, and Trade History",
        description:
          "Review Total Return, Benchmark, CAGR, Sharpe Ratio, Sortino, Max Drawdown, Win Rate, Total Trades, Profit Factor, Avg Trade, Volatility, and vs Benchmark, followed by the Strategy vs. Benchmark area chart and full Trade History table.",
      },
    ],
    uiElements: [
      { label: "Configuration panel", role: "Sets Strategy, Symbol, dates, Starting Capital, Fees %, Slippage %, and Benchmark." },
      { label: "Run Backtest", role: "Executes the historical simulation on the backend." },
      { label: "Portfolio Value chart", role: "Compares your strategy equity curve against the chosen index benchmark." },
      { label: "Trade History table", role: "Lists every simulated buy and sell date, price, quantity, value, and trade P&L." },
    ],
    callouts: [
      {
        type: "warning",
        title: "Past backtests don't guarantee future returns",
        text: "A strategy that performed well over a past date window may simply fit historical noise (overfitting). Test across different stocks and time periods.",
      },
    ],
    relatedIds: ["trading-strategies", "virtual-investment-advisor", "ai-insights-and-predictions"],
    keywords: ["backtest", "backtesting", "cagr", "sharpe", "sortino", "drawdown", "win rate", "benchmark", "nifty"],
  },
  {
    id: "virtual-investment-advisor",
    categoryId: "advanced-features",
    title: "Virtual Investment Advisor",
    summary: "Generate a diversified Modern Portfolio Theory allocation across 32 Indian large-cap stocks.",
    readTime: "3 min",
    routePath: "/advisor",
    routeLabel: "Open Advisor",
    illustrationId: "advisor",
    overview:
      "The Virtual Investment Advisor (MPT Optimizer) uses 5 years of historical stock data and SciPy SLSQP quadratic optimization to divide a chosen virtual rupee amount across up to 32 Indian large-cap stocks into exact whole-share allocations.",
    steps: [
      {
        title: "Enter an Investment Amount (₹)",
        description:
          "Type any amount of at least ₹10,000, or use the quick cash buttons (25% Cash, 50% Cash, All Cash) or preset pills (₹1 Lakh up to ₹1 Crore).",
      },
      {
        title: "Choose a Risk Profile",
        description:
          "Click Conservative, Balanced, or Aggressive depending on whether you want capital protection, maximum diversification, or higher return tolerance.",
      },
      {
        title: "Click Generate Portfolio Recommendation",
        description:
          "Click the gold button to run the SLSQP optimizer on 5-year covariance matrices and pairwise correlations.",
      },
      {
        title: "Inspect metrics, stock table, and sector chart",
        description:
          "Review the 5 KPI tiles (Expected Return, Portfolio Volatility, Sharpe Ratio vs. 6.5% risk-free rate, Effective Holdings, Diversification), the Recommended Stock Allocation table (with exact Shares, Rupees, Weight, and Uninvested Cash), the Sector Distribution donut chart, and any High Pairwise Correlation Warnings.",
      },
    ],
    uiElements: [
      { label: "25% Cash / 50% Cash / All Cash & Presets", role: "Quickly fills the Investment Amount field from your available cash or standard rupee presets." },
      { label: "Generate Portfolio Recommendation", role: "Runs the backend MPT optimizer and renders the allocation report." },
      { label: "Recommended Stock Allocation", role: "Lists each stock, sector, weight %, rupee amount, last price, whole shares, and risk level; click any stock to open its trade page." },
      { label: "Sector Distribution", role: "Interactive donut chart and sector percentage breakdown." },
    ],
    callouts: [
      {
        type: "note",
        title: "Advisory output only — no auto-trading",
        text: "The Advisor produces a suggested allocation plan for educational study. It does not automatically buy stocks for you, and historical expected return is not a guarantee of future performance.",
      },
    ],
    relatedIds: ["conservative-balanced-and-aggressive-risk-profiles", "buying-stocks", "understanding-portfolio-holdings"],
    keywords: ["advisor", "mpt", "modern portfolio theory", "allocation", "slsqp", "sharpe", "sector", "diversification"],
  },
  {
    id: "conservative-balanced-and-aggressive-risk-profiles",
    categoryId: "advanced-features",
    title: "Conservative, Balanced and Aggressive Risk Profiles",
    summary: "Compare how each Advisor risk profile constrains stock weights, sector caps, volatility, and objectives.",
    readTime: "3 min",
    routePath: "/advisor",
    routeLabel: "Compare Profiles in Advisor",
    illustrationId: "risk-profiles",
    overview:
      "Each of the three Virtual Investment Advisor profiles applies distinct mathematical constraints and optimization goals when constructing a portfolio.",
    steps: [
      {
        title: "Conservative — Protect capital",
        description:
          "Select Conservative to prioritize capital preservation. It minimizes portfolio variance (risk aversion 40.0), filters exclusively for lower-volatility stocks (annual volatility ≤ 26%), caps any single stock at 15%, and caps any sector at 30%.",
      },
      {
        title: "Balanced — Balance risk & return",
        description:
          "Select Balanced (the default) to maximize the diversification ratio across uncorrelated holdings while ignoring noisy historical return forecasts. It caps any single stock at 15% and any sector at 35%, with no hard per-stock volatility cutoff.",
      },
      {
        title: "Aggressive — Maximum return",
        description:
          "Select Aggressive for utility optimization that seeks higher expected return (risk aversion 2.0) and tolerates higher volatility, allowing up to 25% in a single stock and up to 45% in a single sector.",
      },
      {
        title: "Compare results across profiles",
        description:
          "Run the same Investment Amount under each profile to observe how Expected Return, Portfolio Volatility, Effective Holdings, and Sector Distribution shift.",
      },
    ],
    uiElements: [
      { label: "Conservative card", role: "Max stock: 15% · Max sector: 30% · Filters stocks with annual volatility ≤ 26%." },
      { label: "Balanced card", role: "Max stock: 15% · Max sector: 35% · Maximizes diversification ratio across uncorrelated stocks." },
      { label: "Aggressive card", role: "Max stock: 25% · Max sector: 45% · Return-seeking utility optimization." },
    ],
    callouts: [
      {
        type: "tip",
        title: "Why Balanced ignores historical return forecasts",
        text: "Short-to-medium historical mean returns are noisy. Maximizing diversification across low-correlation stocks often produces steadier risk-adjusted portfolios than chasing past winners.",
      },
    ],
    relatedIds: ["virtual-investment-advisor", "ai-insights-and-predictions", "profit-and-loss"],
    keywords: ["conservative", "balanced", "aggressive", "risk profile", "volatility", "sector cap", "diversification"],
  },

  // ─── AI FEATURES ──────────────────────────────────────────────────────────
  {
    id: "ai-insights-and-predictions",
    categoryId: "ai-features",
    title: "AI Insights and Predictions",
    summary: "Read the Risk Forecast (Model 3) and directional XGBoost models (Model 1 & Model 2) with honest held-out scores.",
    readTime: "3 min",
    routePath: "/insights",
    routeLabel: "Open AI Insights",
    illustrationId: "ai-insights",
    overview:
      "AI Insights presents outputs from three XGBoost models trained on 10 Indian stocks (SBIN, RELIANCE, HDFCBANK, ABCAPITAL, ICICIBANK, INFY, TCS, ITC, LT, BHARTIARTL). Crucially, the page displays honest held-out test metrics measured on post-training data so you know where the models actually have an edge—and where they do not.",
    steps: [
      {
        title: "Read the honest held-out performance banner first",
        description:
          "The top banner reports exact held-out test accuracy and AUC compared to naive baselines. Short-term price direction (Model 1 and Model 2) is close to unpredictable from daily technicals, whereas Model 3 (Risk Forecast) shows a real, repeatable edge on volatility.",
      },
      {
        title: "Use the Risk Forecast tab (Model 3) for position sizing",
        description:
          "Defaulting to Risk Forecast, check each stock's Volatility now (annualised), Chance risk rises over the next 10 trading days, and Outlook (e.g., rising or falling). Use rising risk warnings to size positions more conservatively.",
      },
      {
        title: "Explore Model 1 (UP / DOWN) and Model 2 (BUY / HOLD / SELL)",
        description:
          "Switch to the Model 1 tab for binary 5-day UP/DOWN probabilities and Avg 5-day Outcome, or Model 2 for 3-class BUY/HOLD/SELL cards (+/-1.5% bands). Treat these directional signals strictly as weak experimental evidence.",
      },
      {
        title: "Refresh or click into a stock",
        description:
          "Click Refresh on Model 1 or Model 2 to recompute signals from the latest candles, or click any ticker symbol to open its Stock Detail page.",
      },
    ],
    uiElements: [
      { label: "Risk Forecast tab (Model 3)", role: "Forecasts whether the next 10 trading days will be more volatile than the past 20." },
      { label: "Model 1 tab", role: "Single global XGBoost binary UP/DOWN classifier over a 5-day horizon." },
      { label: "Model 2 tab", role: "Pooled 3-class XGBoost BUY/HOLD/SELL classifier with probability bars." },
      { label: "Refresh button", role: "Re-runs inference against the latest market candles." },
    ],
    callouts: [
      {
        type: "warning",
        title: "No return guarantees",
        text: "AI predictions are experimental and for educational purposes only. Model 1 and Model 2 perform close to baseline coin-flip levels on held-out direction—never rely on them as financial advice or guaranteed profit signals.",
      },
    ],
    relatedIds: ["viewing-stock-details", "news-analysis-and-sentiment", "ai-coach-chatbot"],
    keywords: ["ai insights", "xgboost", "model 1", "model 2", "model 3", "risk forecast", "volatility", "auc", "accuracy"],
  },
  {
    id: "news-analysis-and-sentiment",
    categoryId: "ai-features",
    title: "News Analysis and Sentiment",
    summary: "Browse market headlines, filter by stock or Bullish/Bearish/Neutral sentiment, and check feed status.",
    readTime: "2 min",
    routePath: "/news-analysis",
    routeLabel: "Open News Analysis",
    illustrationId: "news-analysis",
    overview:
      "The News Analysis (Market News) page aggregates financial news for the 10 tracked Indian stocks and tags each headline as Bullish (positive), Bearish (negative), or Neutral.",
    steps: [
      {
        title: "Check the LIVE or CURATED status badge",
        description:
          "At the top next to Market News, LIVE indicates live GNews headlines are active, while CURATED indicates built-in sample/curated news is shown (when no GNEWS_API_KEY is configured on the server).",
      },
      {
        title: "Filter by stock chip",
        description:
          "Click All for top market headlines, or click any of the 10 stock chips (SBIN, RELIANCE, HDFCBANK, ABCAPITAL, ICICIBANK, INFY, TCS, ITC, LT, BHARTIARTL) to focus on one company.",
      },
      {
        title: "Filter by sentiment tab",
        description:
          "Use the All, Bullish, Bearish, and Neutral tabs (each displays its article count) to inspect positive or negative coverage.",
      },
      {
        title: "Read and refresh headlines",
        description:
          "Click the featured story or any article card to read the full source article in a new tab, and use Refresh in the top right to fetch updates.",
      },
    ],
    uiElements: [
      { label: "LIVE / CURATED badge", role: "Shows whether headlines are fetched live via GNews API or served from curated fallback." },
      { label: "Stock chips", role: "Switches between All market news and company-specific feeds for 10 stocks." },
      { label: "All / Bullish / Bearish / Neutral tabs", role: "Filters loaded articles by computed sentiment." },
      { label: "Refresh button", role: "Re-fetches headlines for the active stock filter." },
    ],
    callouts: [
      {
        type: "note",
        title: "Educational sentiment only",
        text: "Automated headline sentiment can misread nuance or sarcasm and is provided solely for educational context, not trading advice.",
      },
    ],
    relatedIds: ["ai-insights-and-predictions", "ai-coach-chatbot", "exploring-the-stock-market"],
    keywords: ["news", "sentiment", "bullish", "bearish", "neutral", "gnews", "headlines", "curated"],
  },
  {
    id: "ai-coach-chatbot",
    categoryId: "ai-features",
    title: "AI Coach Chatbot",
    summary: "Ask questions about trading concepts, live stock quotes, or your portfolio using the AI Trading Coach.",
    readTime: "3 min",
    routePath: "/coach",
    routeLabel: "Open AI Coach",
    illustrationId: "ai-coach",
    overview:
      "The AI Trading Coach is an interactive assistant that explains trading indicators and concepts, inspects live stock prices and market status, and reviews your own holdings and recent trades through read-only tools.",
    steps: [
      {
        title: "Check the active mode badge",
        description:
          "Next to AI Trading Coach, a status badge shows whether full LLM chat is active (AI CHAT · GROQ or GEMINI) or BASIC MODE (built-in responses with live stock, market, and portfolio data plus short lessons).",
      },
      {
        title: "Type a question or click Quick Questions",
        description:
          "Type into \"Ask about indicators, strategies, your portfolio…\" and press Enter or Send. On desktop, you can also click any starter prompt under Quick Questions (e.g., \"Explain RSI and how to use it\" or \"Analyze my portfolio risk\").",
      },
      {
        title: "Review context sources used",
        description:
          "After a live reply, the status badge updates to show which read-only tools or data sources were consulted (for example portfolio or quote lookups).",
      },
      {
        title: "Reset your conversation anytime",
        description:
          "Click Reset conversation (in the right Context panel on desktop) or Clear chat (in the header on mobile) to clear saved chat history and start fresh.",
      },
    ],
    uiElements: [
      { label: "Quick Questions", role: "Six one-click educational and portfolio prompts on desktop." },
      { label: "Status / Context badge", role: "Shows active AI provider (Groq/Gemini), Basic Mode, or data sources used for the last answer." },
      { label: "Reset conversation / Clear chat", role: "Deletes saved coach history for your account." },
    ],
    callouts: [
      {
        type: "warning",
        title: "Read-only assistant & privacy",
        text: "The AI Coach cannot place or cancel orders on your behalf, and AI answers can make mistakes. When Groq or Gemini is enabled on the server, your prompts and looked-up portfolio context are sent to that provider—do not share personal or sensitive information.",
      },
    ],
    relatedIds: ["ai-insights-and-predictions", "learning-modules", "registration-and-login"],
    keywords: ["coach", "chatbot", "chat", "groq", "gemini", "basic mode", "quick questions", "rsi", "sharpe"],
  },

  // ─── COMMUNITY & LEARNING ─────────────────────────────────────────────────
  {
    id: "leaderboard",
    categoryId: "community-learning",
    title: "Leaderboard",
    summary: "See how your virtual portfolio return, win rate, and trade count rank against other traders.",
    readTime: "2 min",
    routePath: "/leaderboard",
    routeLabel: "Open Leaderboard",
    illustrationId: "leaderboard",
    overview:
      "The Leaderboard ranks all traders by total portfolio return percentage, valuing every trader's open positions at live market prices and refreshing automatically every 60 seconds.",
    steps: [
      {
        title: "View the Top 3 Podium",
        description:
          "The top three traders are featured on the podium (#1 🏆, #2 🥈, #3 🥉) with their Total Return % and Win Rate.",
      },
      {
        title: "Find your rank in the full table",
        description:
          "Below the podium, the full table lists # Rank, Trader, Portfolio Value, Total Return (% and ₹), Win Rate, and Trades. Your own row is highlighted with an amber border and a YOU badge.",
      },
      {
        title: "Track progress toward Achievements",
        description:
          "Reaching the top 10 with at least one completed trade also unlocks the Top 10 achievement on your Profile page.",
      },
    ],
    uiElements: [
      { label: "Top 3 podium", role: "Highlights the top three performing virtual portfolios." },
      { label: "YOU badge", role: "Marks your row in the rankings table." },
      { label: "Win Rate & Trades", role: "Shows the percentage of profitable closed trades and total executed trades." },
    ],
    callouts: [
      {
        type: "tip",
        title: "How to climb steadily",
        text: "Consistent risk management and avoiding over-concentrated positions usually beat all-in bets over time.",
      },
    ],
    relatedIds: ["profit-and-loss", "user-profile", "learning-modules"],
    keywords: ["leaderboard", "rank", "ranking", "podium", "win rate", "top 10", "community"],
  },
  {
    id: "learning-modules",
    categoryId: "community-learning",
    title: "Learning Modules",
    summary: "Work through bite-sized trading lessons, mark lessons complete, and track your learning progress.",
    readTime: "2 min",
    routePath: "/learn",
    routeLabel: "Open Learn",
    illustrationId: "learn",
    overview:
      "The Learn page organizes trading fundamentals into bite-sized modules with progress tracking saved locally in your browser per account.",
    steps: [
      {
        title: "Check your Learning Progress bar",
        description:
          "At the top, view how many lessons you have completed so far, or click Continue to jump straight into the next unfinished lesson.",
      },
      {
        title: "Expand an unlocked module",
        description:
          "Click Market Basics, Reading Charts, or Risk Management to expand its lesson list. (Strategies and Portfolio Building modules are currently marked COMING SOON.)",
      },
      {
        title: "Read a lesson and click Mark as done",
        description:
          "Click any lesson to open the reader modal. Core interactive lessons such as \"What is a stock?\", \"Market vs limit orders\", and \"Candlestick charts\" include full walkthroughs with a Mark as done button; other topics show a coming-soon placeholder while they are being authored.",
      },
    ],
    uiElements: [
      { label: "Continue button", role: "Opens your next incomplete lesson immediately." },
      { label: "Module accordion cards", role: "Expand or collapse lessons and display per-module completion bars." },
      { label: "Mark as done", role: "Records completion in local browser storage and updates your progress percentage." },
    ],
    callouts: [
      {
        type: "note",
        title: "Current curriculum status",
        text: "Three modules (Market Basics, Reading Charts, Risk Management) are unlocked, with full interactive text available on foundational lessons and additional lessons marked coming soon. Meanwhile, you can practice strategies and portfolio building directly on the Strategies, Backtesting, and Advisor pages.",
      },
    ],
    relatedIds: ["ai-coach-chatbot", "market-orders-vs-limit-orders", "viewing-stock-details"],
    keywords: ["learn", "learning", "lessons", "modules", "progress", "candlestick", "basics", "risk management"],
  },

  // ─── ACCOUNT ──────────────────────────────────────────────────────────────
  {
    id: "user-profile",
    categoryId: "account",
    title: "User Profile",
    summary: "View your trader stats, performance summary, and unlocked achievements.",
    readTime: "2 min",
    routePath: "/profile",
    routeLabel: "Open Profile",
    illustrationId: "profile",
    overview:
      "The left column of your Profile page summarizes your trading identity, leaderboard standing, lifetime performance metrics, and milestone achievements.",
    steps: [
      {
        title: "Inspect your avatar and quick stats",
        description:
          "View your initials avatar, Display Name, @username, current leaderboard Rank, total Trades count, and Win Rate.",
      },
      {
        title: "Check the Performance card",
        description:
          "See your current Portfolio Value, Total Return %, Realized P&L, and Win Rate in one compact summary.",
      },
      {
        title: "Track your 4 Achievements",
        description:
          "Unlock First Trade (placed your first trade), First Profit (realized a gain), Strategist (created a strategy), and Top 10 (reached the top 10 with trades).",
      },
    ],
    uiElements: [
      { label: "Identity card", role: "Displays avatar initials, display name, username, rank, trades, and win rate." },
      { label: "Performance card", role: "Summarizes portfolio value, total return, realized P&L, and win rate." },
      { label: "Achievements card", role: "Highlights unlocked milestones at full opacity with a checkmark." },
    ],
    relatedIds: ["settings", "leaderboard", "understanding-portfolio-holdings"],
    callouts: [
      {
        type: "tip",
        title: "Keep your display name recognizable",
        text: "Your Display Name appears on the Leaderboard podium and table for other traders to see.",
      },
    ],
    keywords: ["profile", "achievements", "rank", "performance", "avatar", "username", "badges"],
  },
  {
    id: "settings",
    categoryId: "account",
    title: "Settings",
    summary: "Update your display name, review alert behavior, change your password, or reset your virtual portfolio.",
    readTime: "3 min",
    routePath: "/profile",
    routeLabel: "Open Account Settings",
    illustrationId: "settings",
    overview:
      "All user settings live in the right column of the Profile page, grouped into Account Settings, Alerts you get, Security, and Danger Zone.",
    steps: [
      {
        title: "Update your Display Name",
        description:
          "Under Account Settings, edit the Display Name field (up to 50 characters) and click Save Changes. Note that Username and Email are read-only.",
      },
      {
        title: "Review how Alerts work",
        description:
          "The Alerts you get card explains the three built-in alert channels: Bell icon notifications (order fills and cancelled limit orders), pre-buy risk warnings, and Portfolio page risk alerts.",
      },
      {
        title: "Change your password",
        description:
          "Under Security, enter your Current Password and a New Password (8+ characters), then click Update Password.",
      },
      {
        title: "Reset your virtual portfolio (Danger Zone)",
        description:
          "If you want a fresh start at ₹1,00,00,000, click Reset Portfolio under Danger Zone and confirm. This permanently deletes all positions, orders, and trades.",
      },
    ],
    uiElements: [
      { label: "Save Changes", role: "Persists your updated Display Name to the backend and sidebar footer." },
      { label: "Update Password", role: "Validates your current password and updates your login credentials." },
      { label: "Reset Portfolio", role: "Irreversibly wipes positions, orders, and transactions and restores starting virtual cash." },
    ],
    callouts: [
      {
        type: "warning",
        title: "Reset Portfolio cannot be undone",
        text: "Resetting your portfolio deletes every open position, pending limit order, and filled transaction permanently. Backtest results and strategies are separate, but your trading ledger starts from zero.",
      },
    ],
    relatedIds: ["user-profile", "registration-and-login", "troubleshooting"],
    keywords: ["settings", "display name", "password", "security", "reset portfolio", "danger zone", "alerts"],
  },
  {
    id: "frequently-asked-questions",
    categoryId: "account",
    title: "Frequently Asked Questions",
    summary: "Quick answers on virtual funds, supported stocks, fees, AI accuracy, and demo mode.",
    readTime: "3 min",
    illustrationId: "faq",
    overview:
      "Common questions answered directly from how Faux Trading Arena is built and configured.",
    steps: [
      {
        title: "Is any real money involved?",
        description:
          "No. Every account uses virtual Indian rupees (starting at ₹1,00,00,000) for educational practice only. There are no deposits, withdrawals, or real brokerage connections.",
      },
      {
        title: "Which stocks can I trade, and which have AI models?",
        description:
          "You can trade all 51 stocks in the Market (Nifty 50 + Aditya Birla Capital). The XGBoost AI models (Model 1, Model 2, Risk Forecast) and News Analysis chips cover 10 large-cap stocks: SBIN, TCS, INFY, RELIANCE, HDFCBANK, ICICIBANK, ITC, LT, BHARTIARTL, and ABCAPITAL.",
      },
      {
        title: "Why do trades include a 0.1% fee and slippage?",
        description:
          "To keep simulations realistic, filled trades deduct a 0.1% fee and market orders apply simulated slippage (0.05% default) against the trader so you do not overestimate short-term profits.",
      },
      {
        title: "Are AI predictions or Advisor allocations guaranteed to make money?",
        description:
          "No. As shown on the AI Insights page, short-term direction models perform near baseline coin-flip accuracy on held-out data; only Risk Forecast (Model 3) shows a consistent edge for estimating volatility. Advisor allocations use historical data and are strictly educational.",
      },
      {
        title: "Can the AI Coach place trades for me?",
        description:
          "No. The AI Coach only has read-only tools for quotes, market status, holdings, and recent trades. Only you can place or cancel orders.",
      },
    ],
    uiElements: [
      { label: "51 Market stocks", role: "Full charting, stats, risk checks, and virtual order execution." },
      { label: "10 AI-covered stocks", role: "Supported by XGBoost Model 1, Model 2, Model 3, and stock-specific news chips." },
      { label: "32 Advisor stocks", role: "Large-cap Indian universe evaluated by the MPT portfolio optimizer." },
    ],
    callouts: [
      {
        type: "tip",
        title: "Want to start over?",
        text: "You can reset your virtual portfolio back to ₹1 crore anytime from Profile → Danger Zone → Reset Portfolio.",
      },
    ],
    relatedIds: ["introduction", "ai-insights-and-predictions", "troubleshooting"],
    keywords: ["faq", "questions", "real money", "fees", "slippage", "stocks", "ai accuracy", "demo"],
  },
  {
    id: "troubleshooting",
    categoryId: "account",
    title: "Troubleshooting",
    summary: "Fix common issues with missing live prices, order rejections, offline news, or AI Coach mode.",
    readTime: "3 min",
    illustrationId: "troubleshooting",
    overview:
      "If a chart looks empty, an order is disabled, or a feed says offline, check the causes and fixes below.",
    steps: [
      {
        title: "Prices say \"Offline\" or \"Live price unavailable\"",
        description:
          "Check the TopBar status pill and ensure the FastAPI backend is running on port 8000 and can reach Yahoo Finance. By design, the app shows unavailable rather than displaying fabricated prices.",
      },
      {
        title: "The Review Buy / Review Sell button is disabled",
        description:
          "Verify you entered a valid quantity (0.0001 to 1,000,000,000), a valid Limit Price (for limit orders), and that you have enough unreserved Virtual Cash (for buys) or held shares (for sells). Remember open limit orders reserve cash or shares.",
      },
      {
        title: "Orders are rejected when market is closed",
        description:
          "If the backend is configured with ENFORCE_MARKET_HOURS=true, market orders are only accepted during NSE hours. Either place a limit order or trade during open market hours.",
      },
      {
        title: "News shows CURATED instead of LIVE, or Coach says BASIC MODE",
        description:
          "Live news images/articles require GNEWS_API_KEY in backend/.env, and full conversational AI Coach requires either GROQ_API_KEY or GEMINI_API_KEY in backend/.env followed by a backend restart.",
      },
      {
        title: "Demo login or portfolio data fails to load",
        description:
          "If you see \"Is the backend running?\" on Login or Dashboard, start the backend server (uvicorn app.main:app --reload --port 8000) and refresh the browser.",
      },
    ],
    uiElements: [
      { label: "TopBar status badge", role: "Shows Connecting…, Live, Last close, or Offline with the last IST update time." },
      { label: "Inline Trade errors", role: "Explains invalid quantities, insufficient cash, or insufficient shares directly below the Trade impact estimate." },
      { label: "Refresh buttons", role: "Available on Portfolio, Orders, Transactions, AI Insights, and Market News to re-fetch server state." },
    ],
    callouts: [
      {
        type: "tip",
        title: "Still stuck?",
        text: "Check the Bell notifications for recent order fills/cancellations, or check Open orders on the Orders page if cash or shares appear missing.",
      },
    ],
    relatedIds: ["frequently-asked-questions", "cash-balance", "settings"],
    keywords: ["troubleshooting", "error", "offline", "disabled", "unavailable", "basic mode", "curated", "backend"],
  },
];

export function getCategoryById(id: ManualCategoryId): ManualCategory | undefined {
  return MANUAL_CATEGORIES.find((c) => c.id === id);
}

export function getTopicById(id: string): ManualTopic | undefined {
  return MANUAL_TOPICS.find((t) => t.id === id);
}

export function searchManualTopics(query: string): ManualTopic[] {
  const q = query.trim().toLowerCase();
  if (!q) return MANUAL_TOPICS;
  const terms = q.split(/\s+/).filter(Boolean);

  return MANUAL_TOPICS.filter((topic) => {
    const cat = getCategoryById(topic.categoryId);
    const haystack = [
      topic.title,
      topic.summary,
      topic.overview,
      cat?.title ?? "",
      ...topic.keywords,
      ...topic.steps.map((s) => `${s.title} ${s.description}`),
      ...topic.uiElements.map((u) => `${u.label} ${u.role}`),
    ]
      .join(" ")
      .toLowerCase();

    return terms.every((term) => haystack.includes(term));
  });
}

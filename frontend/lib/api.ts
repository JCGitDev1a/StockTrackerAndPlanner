const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

// The API sends decimal numbers as strings, so that they stay exact.

export type LoginResponse = {
  access_token: string;
  token_type: string;
};

export type Account = {
  id: string;
  name: string;
  account_type: string;
  tax_treatment: "taxable" | "tax_deferred" | "roth" | null;
  owner_name: string | null;
  closed_on: string | null;
  pension_monthly_amount: string | null;
  pension_starts_on: string | null;
  created_at: string;
};

// Decimal amounts are sent as the text that was typed, to keep them exact.
export type AccountDetails = {
  name: string;
  account_type: string;
  owner_name: string | null;
  pension_monthly_amount: string | null;
  pension_starts_on: string | null;
};

export type AccountChanges = Partial<
  AccountDetails & { closed_on: string | null }
>;

export type DashboardSummary = {
  total_market_value: string;
  total_cost_basis: string;
  total_unrealized_gain_loss: string;
  monthly_dividend_income: string;
  quarterly_dividend_income: string;
  annual_dividend_income: string;
  holdings_count: number;
  watchlist_count: number;
};

export type CombinedPortfolio = {
  total_market_value: string;
  total_cost_basis: string;
  total_unrealized_gain_loss: string;
  monthly_dividend_income: string;
  quarterly_dividend_income: string;
  annual_dividend_income: string;
  monthly_pension_income: string;
  annual_pension_income: string;
  accounts: { account: Account; summary: DashboardSummary }[];
};

export type PortfolioFilters = {
  // An empty name means accounts without an owner.
  owner_name?: string;
  category?: "taxable" | "retirement";
  tax_treatment?: "taxable" | "tax_deferred" | "roth";
  include_closed?: boolean;
};

export type PerformanceSummary = {
  current_market_value: string;
  current_cost_basis: string;
  current_gain_loss: string;
  current_gain_loss_percent: string | null;
  realized_gain_loss: string;
};

export type RealizedSale = {
  symbol: string;
  company: string;
  sale_date: string;
  shares: string;
  proceeds: string;
  cost_basis: string;
  realized_gain_loss: string;
};

export type PortfolioTimelinePoint = {
  date: string;
  portfolio_value: string;
};

export type Holding = {
  security_id: string;
  symbol: string;
  company: string;
  shares: string;
  total_basis: string | null;
  average_cost: string | null;
  current_price: string | null;
  market_value: string | null;
  unrealized_gain_loss: string | null;
};

export type Transaction = {
  id: string;
  account_id: string;
  security_id: string;
  type: string;
  shares: string | null;
  price: string | null;
  cash_amount: string | null;
  transaction_date: string;
  created_at: string;
};

export type DividendEvent = {
  id: string;
  security_id: string;
  ex_date: string | null;
  pay_date: string;
  amount: string;
  source_provider: string;
};

export type PriceHistoryPoint = {
  security_id: string;
  price_date: string;
  price: string;
  source_provider: string;
};

export type Security = {
  id: string;
  symbol: string;
  company: string;
};

export type GoalMeasure =
  | "shares"
  | "value"
  | "annual_income"
  | "reinvest_shares";

export type Goal = {
  id: string;
  // Empty when the goal covers the whole account.
  symbol: string | null;
  measure: GoalMeasure;
  target: string;
  current: string | null;
  percent: string | null;
  shares_to_buy: string | null;
  cost: string | null;
  years_by_reinvesting: string | null;
  // What the app needs before it can work out the goal.
  missing: "price" | "dividend" | null;
};

export type NewGoal = {
  measure: GoalMeasure;
  target: string;
  security_id: string | null;
};

export type PlannedHolding = {
  symbol: string;
  company: string;
  price: string | null;
  shares: string;
  planned_shares: string;
  value: string | null;
  planned_value: string | null;
  annual_income: string;
  planned_annual_income: string;
  cost: string | null;
};

export type Plan = {
  goals: Goal[];
  holdings: PlannedHolding[];
  totals: {
    value: string;
    planned_value: string;
    annual_income: string;
    planned_annual_income: string;
    cost: string;
  };
};

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    // The API's explanation, when it gave one that can be shown.
    public readonly detail: string | null
  ) {
    super(`Request failed with status ${status}`);
    this.name = "ApiError";
  }
}

async function request<T>(
  path: string,
  init: RequestInit
): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, init);

  if (!response.ok) {
    const body = await response.json().catch(() => null);

    throw new ApiError(
      response.status,
      typeof body?.detail === "string" ? body.detail : null
    );
  }

  return response.json();
}

function get<T>(path: string, token: string): Promise<T> {
  return request<T>(path, {
    headers: { Authorization: `Bearer ${token}` },
  });
}

function send<T>(
  method: "POST" | "PATCH" | "DELETE",
  path: string,
  body: unknown,
  token: string
): Promise<T> {
  return request<T>(path, {
    method,
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(body),
  });
}

export function login(email: string, password: string) {
  return request<LoginResponse>("/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });
}

export function fetchAccounts(token: string) {
  return get<Account[]>("/accounts", token);
}

export function createAccount(details: AccountDetails, token: string) {
  return send<Account>("POST", "/accounts", details, token);
}

export function updateAccount(
  accountId: string,
  changes: AccountChanges,
  token: string
) {
  return send<Account>("PATCH", `/accounts/${accountId}`, changes, token);
}

export function fetchCombinedPortfolio(
  filters: PortfolioFilters,
  token: string
) {
  const query = new URLSearchParams();

  for (const [name, value] of Object.entries(filters)) {
    if (value !== undefined) {
      query.set(name, String(value));
    }
  }

  return get<CombinedPortfolio>(`/portfolio/summary?${query}`, token);
}

export function fetchDashboardSummary(accountId: string, token: string) {
  return get<DashboardSummary>(
    `/accounts/${accountId}/dashboard/summary`,
    token
  );
}

export function fetchPerformanceSummary(accountId: string, token: string) {
  return get<PerformanceSummary>(
    `/accounts/${accountId}/performance/summary`,
    token
  );
}

export function fetchPerformanceTimeline(accountId: string, token: string) {
  return get<PortfolioTimelinePoint[]>(
    `/accounts/${accountId}/performance/timeline`,
    token
  );
}

export function fetchRealizedSales(accountId: string, token: string) {
  return get<RealizedSale[]>(
    `/accounts/${accountId}/performance/realized-gains`,
    token
  );
}

export function fetchHoldings(accountId: string, token: string) {
  return get<Holding[]>(`/accounts/${accountId}/holdings`, token);
}

export function fetchHolding(
  accountId: string,
  symbol: string,
  token: string
) {
  return get<Holding>(
    `/accounts/${accountId}/holdings/${encodeURIComponent(symbol)}`,
    token
  );
}

export function fetchHoldingTransactions(
  accountId: string,
  symbol: string,
  token: string
) {
  return get<Transaction[]>(
    `/accounts/${accountId}/transactions/symbol/${encodeURIComponent(symbol)}`,
    token
  );
}

export function fetchDividendEvents(symbol: string, token: string) {
  return get<DividendEvent[]>(
    `/dividend-events/symbol/${encodeURIComponent(symbol)}`,
    token
  );
}

export function fetchPriceHistory(symbol: string, token: string) {
  return get<PriceHistoryPoint[]>(
    `/market-data/history/${encodeURIComponent(symbol)}`,
    token
  );
}

export function fetchSecurities(token: string) {
  return get<Security[]>("/securities", token);
}

export function fetchPlan(accountId: string, token: string) {
  return get<Plan>(`/accounts/${accountId}/plan`, token);
}

// Changing a goal returns the updated plan.

export function createGoal(accountId: string, goal: NewGoal, token: string) {
  return send<Plan>("POST", `/accounts/${accountId}/goals`, goal, token);
}

export function updateGoal(
  accountId: string,
  goalId: string,
  target: string,
  token: string
) {
  return send<Plan>(
    "PATCH",
    `/accounts/${accountId}/goals/${goalId}`,
    { target },
    token
  );
}

export function deleteGoal(accountId: string, goalId: string, token: string) {
  return send<Plan>(
    "DELETE",
    `/accounts/${accountId}/goals/${goalId}`,
    undefined,
    token
  );
}

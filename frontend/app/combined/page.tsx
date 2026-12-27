"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import {
  CombinedPortfolio,
  fetchAccounts,
  fetchCombinedPortfolio,
  PortfolioFilters,
} from "@/lib/api";
import {
  formatAccountType,
  formatCurrency,
  gainLossColor,
} from "@/lib/format";
import { loadErrorMessage, rememberAccount } from "@/lib/useAccount";

const SELECT_CLASS = "bg-white border rounded-lg px-3 py-2";

const TYPE_FILTERS: Record<string, PortfolioFilters> = {
  "All types": {},
  Taxable: { category: "taxable" },
  "All retirement": { category: "retirement" },
  "Tax-deferred": { tax_treatment: "tax_deferred" },
  Roth: { tax_treatment: "roth" },
};

// A select can't hold undefined, so these stand for "everyone" and "you".
const EVERYONE = "everyone";
const YOU = "you";
// Keeps a real owner's name from being mistaken for one of those.
const OWNER_PREFIX = "name:";

export default function CombinedPage() {
  const [data, setData] = useState<CombinedPortfolio | null>(null);
  const [owners, setOwners] = useState<string[]>([]);
  const [owner, setOwner] = useState(EVERYONE);
  const [type, setType] = useState("All types");
  const [includeClosed, setIncludeClosed] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    // Set to false when the filters change before this has loaded.
    let current = true;

    async function loadPortfolio() {
      const token = localStorage.getItem("access_token");

      if (!token) {
        setError("Not logged in.");
        return;
      }

      const filters: PortfolioFilters = {
        ...TYPE_FILTERS[type],
        include_closed: includeClosed,
      };

      if (owner === YOU) {
        filters.owner_name = "";
      } else if (owner !== EVERYONE) {
        filters.owner_name = owner.slice(OWNER_PREFIX.length);
      }

      try {
        const [portfolio, accounts] = await Promise.all([
          fetchCombinedPortfolio(filters, token),
          fetchAccounts(token),
        ]);

        if (current) {
          setData(portfolio);
          setOwners(uniqueOwners(accounts.map((item) => item.owner_name)));
          setError("");
        }
      } catch (err) {
        if (current) {
          setError(loadErrorMessage(err, "Failed to load combined totals."));
        }
      }
    }

    loadPortfolio();

    return () => {
      current = false;
    };
  }, [owner, type, includeClosed]);

  if (error) {
    return <main className="p-8 text-red-600">{error}</main>;
  }

  if (!data) {
    return <main className="p-8">Loading combined totals...</main>;
  }

  return (
    <main className="min-h-screen bg-gray-100 p-8">
      <h1 className="text-3xl font-bold mb-4">
        Combined Totals
      </h1>

      <div className="flex flex-wrap items-center gap-6 mb-6">
        <label className="flex items-center gap-2">
          Owner
          <select
            value={owner}
            onChange={(event) => setOwner(event.target.value)}
            className={SELECT_CLASS}
          >
            <option value={EVERYONE}>Everyone</option>
            <option value={YOU}>You</option>
            {owners.map((name) => (
              <option key={name} value={OWNER_PREFIX + name}>
                {name}
              </option>
            ))}
          </select>
        </label>

        <label className="flex items-center gap-2">
          Type
          <select
            value={type}
            onChange={(event) => setType(event.target.value)}
            className={SELECT_CLASS}
          >
            {Object.keys(TYPE_FILTERS).map((name) => (
              <option key={name}>{name}</option>
            ))}
          </select>
        </label>

        <label className="flex items-center gap-2">
          <input
            type="checkbox"
            checked={includeClosed}
            onChange={(event) => setIncludeClosed(event.target.checked)}
          />
          Include closed accounts
        </label>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
        <TotalCard title="Market Value" value={data.total_market_value} />
        <TotalCard title="Cost Basis" value={data.total_cost_basis} />
        <TotalCard
          title="Gain / Loss"
          value={data.total_unrealized_gain_loss}
          colored
        />
        <TotalCard
          title="Monthly Dividend Income"
          value={data.monthly_dividend_income}
        />
        <TotalCard
          title="Annual Dividend Income"
          value={data.annual_dividend_income}
        />
        <TotalCard
          title="Monthly Pension Income"
          value={data.monthly_pension_income}
        />
      </div>

      {data.accounts.length === 0 ? (
        <p>No accounts match.</p>
      ) : (
        <div className="bg-white rounded-xl shadow overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-gray-200">
              <tr>
                <th className="text-left p-3">Account</th>
                <th className="text-left p-3">Type</th>
                <th className="text-left p-3">Owner</th>
                <th className="text-right p-3">Market Value</th>
                <th className="text-right p-3">Cost Basis</th>
                <th className="text-right p-3">Gain / Loss</th>
                <th className="text-right p-3">Annual Dividends</th>
              </tr>
            </thead>

            <tbody>
              {data.accounts.map(({ account, summary }) => (
                <tr key={account.id} className="border-t">
                  <td className="p-3 font-medium">
                    <Link
                      href="/dashboard"
                      onClick={() => rememberAccount(account.id)}
                      className="text-blue-600 hover:underline"
                    >
                      {account.name}
                    </Link>
                    {account.closed_on && " (closed)"}
                  </td>

                  <td className="p-3">
                    {formatAccountType(account.account_type)}
                  </td>

                  <td className="p-3">{account.owner_name ?? "You"}</td>

                  <td className="p-3 text-right">
                    {formatCurrency(summary.total_market_value)}
                  </td>

                  <td className="p-3 text-right">
                    {formatCurrency(summary.total_cost_basis)}
                  </td>

                  <td
                    className={`p-3 text-right ${gainLossColor(
                      summary.total_unrealized_gain_loss
                    )}`}
                  >
                    {formatCurrency(summary.total_unrealized_gain_loss)}
                  </td>

                  <td className="p-3 text-right">
                    {formatCurrency(summary.annual_dividend_income)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </main>
  );
}

/** The API ignores capitals when it filters, so list each name once. */
function uniqueOwners(names: (string | null)[]): string[] {
  const byName = new Map<string, string>();

  for (const name of names) {
    if (name && !byName.has(name.toLowerCase())) {
      byName.set(name.toLowerCase(), name);
    }
  }

  return [...byName.values()].sort((a, b) => a.localeCompare(b));
}

function TotalCard({
  title,
  value,
  colored = false,
}: {
  title: string;
  value: string;
  colored?: boolean;
}) {
  return (
    <div className="bg-white rounded-xl shadow p-5">
      <div className="text-sm text-gray-500">{title}</div>
      <div
        className={`text-2xl font-bold mt-2 ${colored ? gainLossColor(value) : ""}`}
      >
        {formatCurrency(value)}
      </div>
    </div>
  );
}

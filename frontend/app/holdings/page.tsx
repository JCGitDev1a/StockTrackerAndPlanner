"use client";

import { useEffect, useState } from "react";

import {
  fetchHoldings,
  Holding,
} from "@/lib/api";

import {
  formatCurrency,
  formatNumber,
  gainLossColor,
} from "@/lib/format";

import { useAccount } from "@/lib/useAccount";

import AccountSelector from "@/components/AccountSelector";

import Link from "next/link";

type AccountHoldings = {
  accountId: string;
  holdings: Holding[];
};

export default function HoldingsPage() {
  const {
    token,
    accounts,
    account,
    selectAccount,
    error: accountError,
  } = useAccount();

  const [data, setData] = useState<AccountHoldings | null>(null);
  const [error, setError] = useState("");

  const accountId = account?.id;

  useEffect(() => {
    if (!accountId) {
      return;
    }

    // Set to false when another account is chosen before this one has loaded.
    let current = true;

    async function loadHoldings(id: string) {
      try {
        const holdings = await fetchHoldings(id, token);

        if (current) {
          setData({ accountId: id, holdings });
          setError("");
        }
      } catch {
        if (current) {
          setError("Failed to load holdings.");
        }
      }
    }

    loadHoldings(accountId);

    return () => {
      current = false;
    };
  }, [accountId, token]);

  if (accountError) {
    return <main className="p-8 text-red-600">{accountError}</main>;
  }

  if (!account) {
    return <main className="p-8">Loading holdings...</main>;
  }

  return (
    <main className="min-h-screen bg-gray-100 p-8">
      <div className="mb-6">
        <h1 className="text-3xl font-bold">
          Holdings
        </h1>

        <AccountSelector
          accounts={accounts}
          account={account}
          onSelect={selectAccount}
        />
      </div>

      {error ? (
        <p className="text-red-600">{error}</p>
      ) : data?.accountId !== account.id ? (
        <p>Loading holdings...</p>
      ) : data.holdings.length === 0 ? (
        <p>No holdings in this account.</p>
      ) : (
        <div className="bg-white rounded-xl shadow overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-gray-200">
              <tr>
                <th className="text-left p-3">
                  Symbol
                </th>

                <th className="text-left p-3">
                  Company
                </th>

                <th className="text-right p-3">
                  Shares
                </th>

                <th className="text-right p-3">
                  Avg Cost
                </th>

                <th className="text-right p-3">
                  Current Price
                </th>

                <th className="text-right p-3">
                  Market Value
                </th>

                <th className="text-right p-3">
                  Gain / Loss
                </th>
              </tr>
            </thead>

            <tbody>
              {data.holdings.map((holding) => (
                <tr
                  key={holding.security_id}
                  className="border-t"
                >
                  <td className="p-3 font-medium">
                    <Link
                      href={`/holdings/${holding.symbol}`}
                      className="text-blue-600 hover:underline"
                    >
                      {holding.symbol}
                    </Link>
                  </td>                

                  <td className="p-3">
                    {holding.company}
                  </td>

                  <td className="p-3 text-right">
                    {formatNumber(holding.shares, 4)}
                  </td>

                  <td className="p-3 text-right">
                    {formatCurrency(holding.average_cost)}
                  </td>

                  <td className="p-3 text-right">
                    {formatCurrency(holding.current_price)}
                  </td>

                  <td className="p-3 text-right">
                    {formatCurrency(holding.market_value)}
                  </td>

                  <td
                    className={`p-3 text-right ${gainLossColor(
                      holding.unrealized_gain_loss
                    )}`}
                  >
                    {formatCurrency(
                      holding.unrealized_gain_loss
                    )}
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

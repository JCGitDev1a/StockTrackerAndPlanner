"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import AccountSelector from "@/components/AccountSelector";
import {
  fetchPerformanceSummary,
  fetchRealizedSales,
  RealizedSale,
} from "@/lib/api";
import {
  formatCurrency,
  formatNumber,
  gainLossColor,
} from "@/lib/format";
import { useAccount } from "@/lib/useAccount";

type RealizedGains = {
  accountId: string;
  total: string;
  sales: RealizedSale[];
};

export default function RealizedGainsPage() {
  const {
    token,
    accounts,
    account,
    selectAccount,
    error: accountError,
  } = useAccount();

  const [gains, setGains] = useState<RealizedGains | null>(null);
  const [error, setError] = useState("");

  const accountId = account?.id;

  useEffect(() => {
    if (!accountId) {
      return;
    }

    let current = true;

    async function loadGains(id: string) {
      try {
        const [summary, sales] = await Promise.all([
          fetchPerformanceSummary(id, token),
          fetchRealizedSales(id, token),
        ]);

        if (current) {
          setGains({
            accountId: id,
            total: summary.realized_gain_loss,
            sales,
          });
          setError("");
        }
      } catch {
        if (current) {
          setError("Failed to load realized gains.");
        }
      }
    }

    loadGains(accountId);

    return () => {
      current = false;
    };
  }, [accountId, token]);

  if (accountError) {
    return <main className="p-8 text-red-600">{accountError}</main>;
  }

  if (!account) {
    return <main className="p-8">Loading realized gains...</main>;
  }

  return (
    <main className="min-h-screen bg-gray-100 p-8">
      <div className="mb-6">
        <h1 className="text-3xl font-bold">
          Realized Gains
        </h1>

        <AccountSelector
          accounts={accounts}
          account={account}
          onSelect={selectAccount}
        />
      </div>

      {error ? (
        <p className="text-red-600">{error}</p>
      ) : gains?.accountId !== account.id ? (
        <p>Loading realized gains...</p>
      ) : gains.sales.length === 0 ? (
        <p>No sales recorded in this account.</p>
      ) : (
        <>
          <div className="bg-white rounded-xl shadow p-5 mb-6 max-w-sm">
            <div className="text-sm text-gray-500">
              Total Realized Gain / Loss
            </div>

            <div
              className={`text-2xl font-bold mt-2 ${gainLossColor(gains.total)}`}
            >
              {formatCurrency(gains.total)}
            </div>
          </div>

          <div className="bg-white rounded-xl shadow overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-200">
                <tr>
                  <th className="text-left p-3">Date Sold</th>
                  <th className="text-left p-3">Symbol</th>
                  <th className="text-left p-3">Company</th>
                  <th className="text-right p-3">Shares</th>
                  <th className="text-right p-3">Proceeds</th>
                  <th className="text-right p-3">Cost Basis</th>
                  <th className="text-right p-3">Gain / Loss</th>
                </tr>
              </thead>

              <tbody>
                {gains.sales.map((sale, index) => (
                  // One symbol can be sold twice in a day, and sales have no id.
                  <tr key={index} className="border-t">
                    <td className="p-3">{sale.sale_date}</td>

                    <td className="p-3 font-medium">
                      <Link
                        href={`/holdings/${encodeURIComponent(sale.symbol)}`}
                        className="text-blue-600 hover:underline"
                      >
                        {sale.symbol}
                      </Link>
                    </td>

                    <td className="p-3">{sale.company}</td>

                    <td className="p-3 text-right">
                      {formatNumber(sale.shares, 4)}
                    </td>

                    <td className="p-3 text-right">
                      {formatCurrency(sale.proceeds)}
                    </td>

                    <td className="p-3 text-right">
                      {formatCurrency(sale.cost_basis)}
                    </td>

                    <td
                      className={`p-3 text-right ${gainLossColor(
                        sale.realized_gain_loss
                      )}`}
                    >
                      {formatCurrency(sale.realized_gain_loss)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <p className="text-sm text-gray-600 mt-4">
            Gains use average cost, so they may differ from your
            broker&apos;s tax forms.
          </p>
        </>
      )}
    </main>
  );
}

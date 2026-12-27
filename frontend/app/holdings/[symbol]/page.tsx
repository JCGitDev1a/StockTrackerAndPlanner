"use client";

import { useEffect, useState } from "react";

import {
  ApiError,
  fetchHolding,
  fetchHoldingTransactions,
  Holding,
  Transaction,
  fetchDividendEvents,
  DividendEvent,
  fetchPriceHistory,
  PriceHistoryPoint,
} from "@/lib/api";

import {
  formatCurrency,
  formatNumber,
  gainLossColor,
} from "@/lib/format";

import { useAccount } from "@/lib/useAccount";

import AccountSelector from "@/components/AccountSelector";
import PriceHistoryChart from "@/components/PriceHistoryChart";

type HoldingDetail = {
  accountId: string;
  symbol: string;
  // Null when the account has none of these shares now.
  holding: Holding | null;
  transactions: Transaction[];
  dividendEvents: DividendEvent[];
  priceHistory: PriceHistoryPoint[];
};

async function fetchHoldingIfHeld(
  accountId: string,
  symbol: string,
  token: string
) {
  try {
    return await fetchHolding(accountId, symbol, token);
  } catch (err) {
    if (err instanceof ApiError && err.status === 404) {
      return null;
    }

    throw err;
  }
}

type HoldingDetailPageProps = {
  params: Promise<{
    symbol: string;
  }>;
};

export default function HoldingDetailPage({
  params,
}: HoldingDetailPageProps) {
  const {
    token,
    accounts,
    account,
    selectAccount,
    error: accountError,
  } = useAccount();

  const [data, setData] = useState<HoldingDetail | null>(null);
  const [error, setError] = useState("");

  const accountId = account?.id;

  useEffect(() => {
    if (!accountId) {
      return;
    }

    // Set to false when another account is chosen before this one has loaded.
    let current = true;

    async function loadHolding(id: string) {
      try {
        const symbol = decodeURIComponent((await params).symbol).toUpperCase();

        const [holding, transactions, dividendEvents, priceHistory] =
          await Promise.all([
            fetchHoldingIfHeld(id, symbol, token),
            fetchHoldingTransactions(id, symbol, token),
            fetchDividendEvents(symbol, token),
            fetchPriceHistory(symbol, token),
          ]);

        if (current) {
          setData({
            accountId: id,
            symbol,
            holding,
            transactions,
            dividendEvents,
            priceHistory,
          });
          setError("");
        }
      } catch {
        if (current) {
          setError("Failed to load holding.");
        }
      }
    }

    loadHolding(accountId);

    return () => {
      current = false;
    };
  }, [accountId, params, token]);

  if (accountError || error) {
    return (
      <main className="p-8 text-red-600">
        {accountError || error}
      </main>
    );
  }

  if (!account || data?.accountId !== account.id) {
    return (
      <main className="p-8">
        Loading holding...
      </main>
    );
  }

  const { holding, transactions, dividendEvents, priceHistory } = data;

  return (
    <main className="min-h-screen bg-gray-100 p-8">
      <div className="mb-6">
        <h1 className="text-4xl font-bold">
          {data.symbol}
        </h1>

        {holding && (
          <p className="text-gray-600 mt-1">
            {holding.company}
          </p>
        )}

        <AccountSelector
          accounts={accounts}
          account={account}
          onSelect={selectAccount}
        />
      </div>

      {holding ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          <DetailCard
            title="Shares"
            value={formatNumber(
              holding.shares,
              4
            )}
          />

          <DetailCard
            title="Average Cost"
            value={formatCurrency(
              holding.average_cost
            )}
          />

          <DetailCard
            title="Current Price"
            value={formatCurrency(
              holding.current_price
            )}
          />

          <DetailCard
            title="Market Value"
            value={formatCurrency(
              holding.market_value
            )}
          />

          <DetailCard
            title="Cost Basis"
            value={formatCurrency(
              holding.total_basis
            )}
          />

          <DetailCard
            title="Gain / Loss"
            value={formatCurrency(
              holding.unrealized_gain_loss
            )}
            valueClassName={gainLossColor(
              holding.unrealized_gain_loss
            )}
          />
        </div>
      ) : (
        <p>This account doesn&apos;t hold any {data.symbol} shares now.</p>
      )}

      <div className="mt-8">
        <PriceHistoryChart data={priceHistory} />
      </div>

      <div className="mt-8">      
        <h2 className="text-2xl font-bold mb-4">      
          Recent Transactions      
        </h2>      
            
        <div className="bg-white rounded-xl shadow overflow-x-auto">      
          <table className="w-full text-sm">      
            <thead className="bg-gray-200">      
              <tr>      
                <th className="text-left p-3">      
                  Date      
                </th>      
            
                <th className="text-left p-3">      
                  Type      
                </th>      
            
                <th className="text-right p-3">      
                  Shares      
                </th>      
            
                <th className="text-right p-3">      
                  Price      
                </th>      
            
                <th className="text-right p-3">      
                  Cash Amount      
                </th>      
              </tr>      
            </thead>      
            
            <tbody>      
              {transactions.map((tx) => (      
                <tr      
                  key={tx.id}      
                  className="border-t"      
                >      
                  <td className="p-3">      
                    {tx.transaction_date}      
                  </td>      
            
                  <td className="p-3">      
                    {tx.type}      
                  </td>      
            
                  <td className="p-3 text-right">      
                    {formatNumber(tx.shares, 4)}      
                  </td>      
            
                  <td className="p-3 text-right">      
                    {formatCurrency(tx.price)}      
                  </td>      
            
                  <td className="p-3 text-right">      
                    {formatCurrency(      
                      tx.cash_amount      
                    )}      
                  </td>      
                </tr>      
              ))}      
            </tbody>      
          </table>      
        </div>      
      </div>
      
      <div className="mt-8">
        <h2 className="text-2xl font-bold mb-4">
          Dividend History
        </h2>
      
        <div className="bg-white rounded-xl shadow overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-gray-200">
              <tr>
                <th className="text-left p-3">Ex Date</th>
                <th className="text-left p-3">Pay Date</th>
                <th className="text-right p-3">Amount</th>
                <th className="text-left p-3">Source</th>
              </tr>
            </thead>
      
            <tbody>
              {dividendEvents.map((event) => (
                <tr key={event.id} className="border-t">
                  <td className="p-3">{event.ex_date ?? "-"}</td>
                  <td className="p-3">{event.pay_date}</td>
                  <td className="p-3 text-right">
                    {formatCurrency(event.amount)}
                  </td>
                  <td className="p-3">{event.source_provider}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </main>
  );
}

function DetailCard({
  title,
  value,
  valueClassName = "",
}: {
  title: string;
  value: string;
  valueClassName?: string;
}) {
  return (
    <div className="bg-white rounded-xl shadow p-5">
      <div className="text-sm text-gray-500">
        {title}
      </div>

      <div
        className={`text-2xl font-bold mt-2 ${valueClassName}`}
      >
        {value}
      </div>
    </div>
  );
}

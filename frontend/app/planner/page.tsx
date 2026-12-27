"use client";

import { useEffect, useState } from "react";

import AccountSelector from "@/components/AccountSelector";
import GoalForm from "@/components/GoalForm";
import GoalTable from "@/components/GoalTable";
import { fetchPlan, fetchSecurities, Plan, Security } from "@/lib/api";
import { formatCurrency, formatNumber } from "@/lib/format";
import { loadErrorMessage, useAccount } from "@/lib/useAccount";

export default function PlannerPage() {
  const {
    token,
    accounts,
    account,
    selectAccount,
    error: accountError,
  } = useAccount();

  const [loaded, setLoaded] = useState<{
    accountId: string;
    plan: Plan;
    securities: Security[];
  } | null>(null);
  const [error, setError] = useState("");

  const accountId = account?.id;

  useEffect(() => {
    if (!accountId) {
      return;
    }

    let current = true;

    async function loadPlan(id: string) {
      try {
        const [plan, securities] = await Promise.all([
          fetchPlan(id, token),
          fetchSecurities(token),
        ]);

        if (current) {
          setLoaded({ accountId: id, plan, securities });
          setError("");
        }
      } catch (err) {
        if (current) {
          setError(loadErrorMessage(err, "Failed to load the plan."));
        }
      }
    }

    loadPlan(accountId);

    return () => {
      current = false;
    };
  }, [accountId, token]);

  if (accountError) {
    return <main className="p-8 text-red-600">{accountError}</main>;
  }

  if (!account) {
    return <main className="p-8">Loading planner...</main>;
  }

  function showPlan(id: string, plan: Plan) {
    // Ignore an answer for an account that is no longer shown.
    setLoaded((shown) =>
      shown?.accountId === id ? { ...shown, plan } : shown
    );
  }

  return (
    <main className="min-h-screen bg-gray-100 p-8">
      <div className="mb-6">
        <h1 className="text-3xl font-bold">
          Planner
        </h1>

        <AccountSelector
          accounts={accounts}
          account={account}
          onSelect={selectAccount}
        />
      </div>

      {error ? (
        <p className="text-red-600">{error}</p>
      ) : loaded?.accountId !== account.id ? (
        <p>Loading planner...</p>
      ) : (
        <div key={account.id}>
          <GoalForm
            accountId={account.id}
            securities={loaded.securities}
            token={token}
            onSaved={(plan) => showPlan(account.id, plan)}
          />

          {loaded.plan.goals.length === 0 ? (
            <p>No goals yet. Add one above to see what it takes.</p>
          ) : (
            <GoalTable
              accountId={account.id}
              goals={loaded.plan.goals}
              token={token}
              onChanged={(plan) => showPlan(account.id, plan)}
            />
          )}

          {loaded.plan.holdings.length > 0 && (
            <PlannedHoldings plan={loaded.plan} />
          )}
        </div>
      )}
    </main>
  );
}

function PlannedHoldings({ plan }: { plan: Plan }) {
  return (
    <section className="mt-8">
      <h2 className="text-xl font-bold mb-4">Holdings, Now and Planned</h2>

      <div className="bg-white rounded-xl shadow overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-gray-200">
            <tr>
              <th className="text-left p-3">Symbol</th>
              <th className="text-right p-3">Price</th>
              <th className="text-right p-3">Shares</th>
              <th className="text-right p-3">Planned Shares</th>
              <th className="text-right p-3">Value</th>
              <th className="text-right p-3">Planned Value</th>
              <th className="text-right p-3">Annual Dividends</th>
              <th className="text-right p-3">Planned Dividends</th>
              <th className="text-right p-3">Cost</th>
            </tr>
          </thead>

          <tbody>
            {plan.holdings.map((holding) => (
              <tr key={holding.symbol} className="border-t">
                <td className="p-3 font-medium" title={holding.company}>
                  {holding.symbol}
                </td>
                <td className="p-3 text-right">
                  {formatCurrency(holding.price)}
                </td>
                <td className="p-3 text-right">
                  {formatNumber(holding.shares, 4)}
                </td>
                <td className="p-3 text-right">
                  {formatNumber(holding.planned_shares, 4)}
                </td>
                <td className="p-3 text-right">
                  {formatCurrency(holding.value)}
                </td>
                <td className="p-3 text-right">
                  {formatCurrency(holding.planned_value)}
                </td>
                <td className="p-3 text-right">
                  {formatCurrency(holding.annual_income)}
                </td>
                <td className="p-3 text-right">
                  {formatCurrency(holding.planned_annual_income)}
                </td>
                <td className="p-3 text-right">
                  {formatCurrency(holding.cost)}
                </td>
              </tr>
            ))}
          </tbody>

          <tfoot>
            <tr className="border-t-2 font-bold">
              <td className="p-3" colSpan={4}>
                Total
              </td>
              <td className="p-3 text-right">
                {formatCurrency(plan.totals.value)}
              </td>
              <td className="p-3 text-right">
                {formatCurrency(plan.totals.planned_value)}
              </td>
              <td className="p-3 text-right">
                {formatCurrency(plan.totals.annual_income)}
              </td>
              <td className="p-3 text-right">
                {formatCurrency(plan.totals.planned_annual_income)}
              </td>
              <td className="p-3 text-right">
                {formatCurrency(plan.totals.cost)}
              </td>
            </tr>
          </tfoot>
        </table>
      </div>

      <p className="text-sm text-gray-600 mt-4">
        Planned shares meet every goal set for a holding. Dollar goals for the
        whole account aren&apos;t included, because they don&apos;t say which
        holding to buy. All figures use the latest prices and dividends.
      </p>
    </section>
  );
}

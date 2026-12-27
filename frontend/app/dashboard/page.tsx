"use client";

import { useEffect, useState } from "react";

import {
  DashboardSummary,
  fetchDashboardSummary,
  fetchPerformanceSummary,
  fetchPerformanceTimeline,
  PortfolioTimelinePoint,
} from "@/lib/api";

import { formatCurrency, gainLossColor } from "@/lib/format";
import { useAccount } from "@/lib/useAccount";

import AccountSelector from "@/components/AccountSelector";
import PortfolioTimelineChart from "@/components/PortfolioTimelineChart";

type DashboardData = {
  accountId: string;
  summary: DashboardSummary;
  realizedGainLoss: string;
  timeline: PortfolioTimelinePoint[];
};

export default function DashboardPage() {
  const {
    token,
    accounts,
    account,
    selectAccount,
    error: accountError,
  } = useAccount();

  const [data, setData] = useState<DashboardData | null>(null);
  const [error, setError] = useState("");

  const accountId = account?.id;

  useEffect(() => {
    if (!accountId) {
      return;
    }

    // Set to false when another account is chosen before this one has loaded.
    let current = true;

    async function loadDashboard(id: string) {
      try {
        const [summary, performance, timeline] = await Promise.all([
          fetchDashboardSummary(id, token),
          fetchPerformanceSummary(id, token),
          fetchPerformanceTimeline(id, token),
        ]);

        if (current) {
          setData({
            accountId: id,
            summary,
            realizedGainLoss: performance.realized_gain_loss,
            timeline,
          });
          setError("");
        }
      } catch {
        if (current) {
          setError("Failed to load dashboard.");
        }
      }
    }

    loadDashboard(accountId);

    return () => {
      current = false;
    };
  }, [accountId, token]);

  if (accountError) {
    return <main className="p-8 text-red-600">{accountError}</main>;
  }

  if (!account) {
    return <main className="p-8">Loading dashboard...</main>;
  }

  return (
    <main className="min-h-screen bg-gray-100 p-8">
      <div className="mb-6">
        <h1 className="text-3xl font-bold">
          Portfolio Dashboard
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
        <p>Loading dashboard...</p>
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <DashboardCard
              title="Market Value"
              value={formatCurrency(data.summary.total_market_value)}
            />
            <DashboardCard
              title="Cost Basis"
              value={formatCurrency(data.summary.total_cost_basis)}
            />
            <DashboardCard
              title="Gain / Loss"
              value={formatCurrency(data.summary.total_unrealized_gain_loss)}
              valueClassName={gainLossColor(
                data.summary.total_unrealized_gain_loss
              )}
            />
            <DashboardCard
              title="Realized Gain / Loss"
              value={formatCurrency(data.realizedGainLoss)}
              valueClassName={gainLossColor(data.realizedGainLoss)}
            />
            <DashboardCard
              title="Monthly Dividend Income"
              value={formatCurrency(data.summary.monthly_dividend_income)}
            />
            <DashboardCard
              title="Annual Dividend Income"
              value={formatCurrency(data.summary.annual_dividend_income)}
            />
            <DashboardCard
              title="Holdings"
              value={String(data.summary.holdings_count)}
            />
            {account.pension_monthly_amount && (
              <DashboardCard
                title={
                  account.pension_starts_on
                    ? `Monthly Pension from ${account.pension_starts_on}`
                    : "Monthly Pension"
                }
                value={formatCurrency(account.pension_monthly_amount)}
              />
            )}
          </div>

          <PortfolioTimelineChart data={data.timeline} />
        </>
      )}
    </main>
  );
}

function DashboardCard({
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
      <div className="text-sm text-gray-500">{title}</div>
      <div className={`text-2xl font-bold mt-2 ${valueClassName}`}>
        {value}
      </div>
    </div>
  );
}

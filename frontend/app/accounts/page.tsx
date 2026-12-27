"use client";

import { useCallback, useEffect, useState } from "react";

import AccountForm from "@/components/AccountForm";
import { Account, fetchAccounts } from "@/lib/api";
import {
  formatAccountType,
  formatCurrency,
  formatTaxTreatment,
} from "@/lib/format";
import { loadErrorMessage } from "@/lib/useAccount";

export default function AccountsPage() {
  const [token, setToken] = useState("");
  const [accounts, setAccounts] = useState<Account[] | null>(null);
  const [error, setError] = useState("");
  // The account being edited, "new" while adding one, or null.
  const [editing, setEditing] = useState<Account | "new" | null>(null);

  const loadAccounts = useCallback(async () => {
    const savedToken = localStorage.getItem("access_token");

    if (!savedToken) {
      setError("Not logged in.");
      return;
    }

    try {
      const loaded = await fetchAccounts(savedToken);

      setToken(savedToken);
      setAccounts(loaded);
      setError("");
    } catch (err) {
      setError(loadErrorMessage(err, "Failed to load accounts."));
    }
  }, []);

  useEffect(() => {
    async function load() {
      await loadAccounts();
    }

    load();
  }, [loadAccounts]);

  if (error) {
    return <main className="p-8 text-red-600">{error}</main>;
  }

  if (!accounts) {
    return <main className="p-8">Loading accounts...</main>;
  }

  return (
    <main className="min-h-screen bg-gray-100 p-8">
      <div className="mb-6 flex items-center justify-between">
        <h1 className="text-3xl font-bold">
          Accounts
        </h1>

        {editing === null && (
          <button
            onClick={() => setEditing("new")}
            className="bg-black text-white rounded-lg px-4 py-2"
          >
            Add Account
          </button>
        )}
      </div>

      {editing !== null && (
        <AccountForm
          key={editing === "new" ? "new" : editing.id}
          account={editing === "new" ? undefined : editing}
          token={token}
          onSaved={() => {
            setEditing(null);
            loadAccounts();
          }}
          onCancel={() => setEditing(null)}
        />
      )}

      {accounts.length === 0 ? (
        <p>No accounts yet.</p>
      ) : (
        <div className="bg-white rounded-xl shadow overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-gray-200">
              <tr>
                <th className="text-left p-3">Name</th>
                <th className="text-left p-3">Type</th>
                <th className="text-left p-3">Tax Treatment</th>
                <th className="text-left p-3">Owner</th>
                <th className="text-right p-3">Monthly Pension</th>
                <th className="text-left p-3">Status</th>
                <th className="p-3">
                  <span className="sr-only">Actions</span>
                </th>
              </tr>
            </thead>

            <tbody>
              {accounts.map((account) => (
                <tr key={account.id} className="border-t">
                  <td className="p-3 font-medium">{account.name}</td>

                  <td className="p-3">
                    {formatAccountType(account.account_type)}
                  </td>

                  <td className="p-3">
                    {formatTaxTreatment(account.tax_treatment)}
                  </td>

                  <td className="p-3">{account.owner_name ?? "You"}</td>

                  <td className="p-3 text-right">
                    {formatCurrency(account.pension_monthly_amount)}
                    {account.pension_monthly_amount &&
                      account.pension_starts_on && (
                        <div className="text-gray-500">
                          from {account.pension_starts_on}
                        </div>
                      )}
                  </td>

                  <td className="p-3">
                    {account.closed_on
                      ? `Closed ${account.closed_on}`
                      : "Open"}
                  </td>

                  <td className="p-3 text-right">
                    <button
                      onClick={() => setEditing(account)}
                      aria-label={`Edit ${account.name}`}
                      className="text-blue-600 hover:underline"
                    >
                      Edit
                    </button>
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

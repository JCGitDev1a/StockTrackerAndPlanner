"use client";

import { useEffect, useState } from "react";

import { Account, ApiError, fetchAccounts } from "@/lib/api";

const SELECTED_ACCOUNT_KEY = "selected_account_id";

export function rememberAccount(id: string) {
  localStorage.setItem(SELECTED_ACCOUNT_KEY, id);
}

export function loadErrorMessage(err: unknown, fallback: string) {
  return err instanceof ApiError && err.status === 401
    ? "Your session has expired. Please log in again."
    : fallback;
}

/** Loads the user's accounts and remembers which one they are viewing. */
export function useAccount() {
  const [token, setToken] = useState("");
  const [accounts, setAccounts] = useState<Account[]>([]);
  const [account, setAccount] = useState<Account | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadAccounts() {
      const savedToken = localStorage.getItem("access_token");

      if (!savedToken) {
        setError("Not logged in.");
        return;
      }

      try {
        const loaded = await fetchAccounts(savedToken);

        if (loaded.length === 0) {
          setError("No accounts yet. Add one on the Accounts page.");
          return;
        }

        const savedId = localStorage.getItem(SELECTED_ACCOUNT_KEY);

        setToken(savedToken);
        setAccounts(loaded);
        setAccount(
          loaded.find((item) => item.id === savedId) ?? loaded[0]
        );
      } catch (err) {
        setError(loadErrorMessage(err, "Failed to load accounts."));
      }
    }

    loadAccounts();
  }, []);

  function selectAccount(id: string) {
    const selected = accounts.find((item) => item.id === id);

    if (selected) {
      rememberAccount(id);
      setAccount(selected);
    }
  }

  return { token, accounts, account, selectAccount, error };
}

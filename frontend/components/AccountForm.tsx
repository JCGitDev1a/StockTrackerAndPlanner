"use client";

import { FormEvent, ReactNode, useState } from "react";

import {
  Account,
  ApiError,
  createAccount,
  updateAccount,
} from "@/lib/api";
import { ACCOUNT_TYPES, formatAccountType } from "@/lib/format";

type AccountFormProps = {
  // Leave out to add a new account.
  account?: Account;
  token: string;
  onSaved: () => void;
  onCancel: () => void;
};

const INPUT_CLASS = "w-full border rounded-lg px-3 py-2";

export default function AccountForm({
  account,
  token,
  onSaved,
  onCancel,
}: AccountFormProps) {
  const [name, setName] = useState(account?.name ?? "");
  const [type, setType] = useState(account?.account_type ?? "taxable");
  const [owner, setOwner] = useState(account?.owner_name ?? "");
  const [pensionAmount, setPensionAmount] = useState(
    account?.pension_monthly_amount ?? ""
  );
  const [pensionStart, setPensionStart] = useState(
    account?.pension_starts_on ?? ""
  );
  const [closedOn, setClosedOn] = useState(account?.closed_on ?? "");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const isPension = type === "pension";

  // An older account can have a type that is no longer offered.
  const types =
    account && !ACCOUNT_TYPES.includes(account.account_type)
      ? [account.account_type, ...ACCOUNT_TYPES]
      : ACCOUNT_TYPES;

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSaving(true);

    const details = {
      name: name.trim(),
      owner_name: owner.trim() || null,
      pension_monthly_amount: isPension ? pensionAmount || null : null,
      pension_starts_on: isPension ? pensionStart || null : null,
    };

    try {
      if (account) {
        await updateAccount(
          account.id,
          {
            ...details,
            closed_on: closedOn || null,
            // The API refuses an older type, so only send a new choice.
            ...(type !== account.account_type && { account_type: type }),
          },
          token
        );
      } else {
        await createAccount({ ...details, account_type: type }, token);
      }

      onSaved();
    } catch (err) {
      setError(
        (err instanceof ApiError && err.detail) ||
          "The account could not be saved. Check the details and try again."
      );
      setSaving(false);
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="bg-white rounded-xl shadow p-6 mb-6 max-w-xl space-y-4"
    >
      <h2 className="text-xl font-bold">
        {account ? `Edit ${account.name}` : "Add Account"}
      </h2>

      <Field label="Name">
        <input
          required
          maxLength={255}
          value={name}
          onChange={(event) => setName(event.target.value)}
          className={INPUT_CLASS}
        />
      </Field>

      <Field label="Type">
        <select
          value={type}
          onChange={(event) => setType(event.target.value)}
          className={INPUT_CLASS}
        >
          {types.map((item) => (
            <option key={item} value={item}>
              {formatAccountType(item)}
            </option>
          ))}
        </select>
      </Field>

      <Field label="Owner" hint="Leave blank if the account is yours.">
        <input
          maxLength={255}
          value={owner}
          onChange={(event) => setOwner(event.target.value)}
          className={INPUT_CLASS}
        />
      </Field>

      {isPension && (
        <>
          <Field
            label="Monthly amount"
            hint="Leave blank if the pension only has holdings."
          >
            <input
              type="number"
              min="0.01"
              step="0.01"
              value={pensionAmount}
              onChange={(event) => setPensionAmount(event.target.value)}
              className={INPUT_CLASS}
            />
          </Field>

          <Field
            label="Payments start on"
            hint="Leave blank if it is already being paid."
          >
            <input
              type="date"
              value={pensionStart}
              onChange={(event) => setPensionStart(event.target.value)}
              className={INPUT_CLASS}
            />
          </Field>
        </>
      )}

      {account && (
        <Field
          label="Closed on"
          hint="Leave blank for an open account. A closed account keeps its history."
        >
          <input
            type="date"
            value={closedOn}
            onChange={(event) => setClosedOn(event.target.value)}
            className={INPUT_CLASS}
          />
        </Field>
      )}

      {error && (
        <p role="alert" className="text-red-600 text-sm">
          {error}
        </p>
      )}

      <div className="flex gap-3">
        <button
          type="submit"
          disabled={saving}
          className="bg-black text-white rounded-lg px-4 py-2 disabled:opacity-50"
        >
          {saving ? "Saving..." : "Save"}
        </button>

        <button
          type="button"
          onClick={onCancel}
          className="border rounded-lg px-4 py-2"
        >
          Cancel
        </button>
      </div>
    </form>
  );
}

function Field({
  label,
  hint,
  children,
}: {
  label: string;
  hint?: string;
  children: ReactNode;
}) {
  return (
    <label className="block">
      <span className="block mb-1 font-medium">{label}</span>
      {children}
      {hint && (
        <span className="block mt-1 text-sm text-gray-500">{hint}</span>
      )}
    </label>
  );
}

"use client";

import { FormEvent, useState } from "react";

import { ApiError, createGoal, GoalMeasure, Plan, Security } from "@/lib/api";
import { GOAL_MEASURES } from "@/lib/goals";

type GoalFormProps = {
  accountId: string;
  securities: Security[];
  token: string;
  onSaved: (plan: Plan) => void;
};

const INPUT_CLASS = "w-full h-10 border rounded-lg px-3";

export default function GoalForm({
  accountId,
  securities,
  token,
  onSaved,
}: GoalFormProps) {
  const [securityId, setSecurityId] = useState("");
  const [measure, setMeasure] = useState<GoalMeasure>("annual_income");
  const [target, setTarget] = useState("");
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  // A number of shares only makes sense for one holding.
  const measures = GOAL_MEASURES.filter(
    (item) => securityId || item.value !== "shares"
  );

  function selectSecurity(id: string) {
    setSecurityId(id);

    if (!id && measure === "shares") {
      setMeasure("annual_income");
    }
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setSaving(true);

    try {
      onSaved(
        await createGoal(
          accountId,
          { measure, target, security_id: securityId || null },
          token
        )
      );
      setTarget("");
    } catch (err) {
      setError(
        (err instanceof ApiError && err.detail) ||
          "The goal could not be saved. Check the amount and try again."
      );
    } finally {
      setSaving(false);
    }
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="bg-white rounded-xl shadow p-5 mb-6"
    >
      <h2 className="text-xl font-bold mb-4">Add a Goal</h2>

      <div className="grid gap-4 md:grid-cols-4 items-end">
        <label className="block">
          <span className="block mb-1 font-medium">For</span>
          <select
            value={securityId}
            onChange={(event) => selectSecurity(event.target.value)}
            className={INPUT_CLASS}
          >
            <option value="">Whole account</option>
            {securities.map((security) => (
              <option key={security.id} value={security.id}>
                {security.symbol} - {security.company}
              </option>
            ))}
          </select>
        </label>

        <label className="block">
          <span className="block mb-1 font-medium">Goal</span>
          <select
            value={measure}
            onChange={(event) =>
              setMeasure(event.target.value as GoalMeasure)
            }
            className={INPUT_CLASS}
          >
            {measures.map((item) => (
              <option key={item.value} value={item.value}>
                {item.label}
              </option>
            ))}
          </select>
        </label>

        <label className="block">
          <span className="block mb-1 font-medium">Target</span>
          <input
            required
            type="number"
            min="0.000001"
            step="any"
            value={target}
            onChange={(event) => setTarget(event.target.value)}
            className={INPUT_CLASS}
          />
        </label>

        <button
          type="submit"
          disabled={saving}
          className="bg-black text-white rounded-lg px-4 py-2 disabled:opacity-50"
        >
          {saving ? "Saving..." : "Add Goal"}
        </button>
      </div>

      {error && (
        <p role="alert" className="text-red-600 text-sm mt-3">
          {error}
        </p>
      )}
    </form>
  );
}

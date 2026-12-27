"use client";

import { FormEvent, useState } from "react";

import { ApiError, deleteGoal, Goal, Plan, updateGoal } from "@/lib/api";
import { formatCurrency, formatNumber } from "@/lib/format";
import { formatGoalAmount, goalMeasureLabel } from "@/lib/goals";

type GoalTableProps = {
  accountId: string;
  goals: Goal[];
  token: string;
  onChanged: (plan: Plan) => void;
};

const MISSING_MESSAGES = {
  price: "Needs a price",
  dividend: "Needs a dividend",
};

export default function GoalTable({
  accountId,
  goals,
  token,
  onChanged,
}: GoalTableProps) {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [target, setTarget] = useState("");
  const [error, setError] = useState("");

  async function change(action: () => Promise<Plan>) {
    setError("");

    try {
      onChanged(await action());
      setEditingId(null);
    } catch (err) {
      setError(
        (err instanceof ApiError && err.detail) ||
          "The goal could not be changed. Please try again."
      );
    }
  }

  function saveTarget(event: FormEvent<HTMLFormElement>, goal: Goal) {
    event.preventDefault();
    change(() => updateGoal(accountId, goal.id, target, token));
  }

  function startEditing(goal: Goal) {
    // Drop the zeros that the API adds to the end.
    setTarget(String(Number(goal.target)));
    setEditingId(goal.id);
    setError("");
  }

  return (
    <>
      {error && (
        <p role="alert" className="text-red-600 text-sm mb-3">
          {error}
        </p>
      )}

      <div className="bg-white rounded-xl shadow overflow-x-auto">
        <table className="w-full text-sm">
          <thead className="bg-gray-200">
            <tr>
              <th className="text-left p-3">For</th>
              <th className="text-left p-3">Goal</th>
              <th className="text-right p-3">Target</th>
              <th className="text-right p-3">Now</th>
              <th className="text-left p-3">Progress</th>
              <th className="text-right p-3">Shares to Buy</th>
              <th className="text-right p-3">Cost</th>
              <th className="text-right p-3">Years on Dividends Alone</th>
              <th className="p-3">
                <span className="sr-only">Actions</span>
              </th>
            </tr>
          </thead>

          <tbody>
            {goals.map((goal) => {
              const name = goal.symbol ?? "Whole account";
              const measure = goalMeasureLabel(goal.measure);

              return (
                <tr key={goal.id} className="border-t">
                  <td className="p-3 font-medium">{name}</td>
                  <td className="p-3">{measure}</td>

                  <td className="p-3 text-right">
                    {editingId === goal.id ? (
                      <form
                        id={`goal-${goal.id}`}
                        onSubmit={(event) => saveTarget(event, goal)}
                      >
                        <input
                          required
                          autoFocus
                          type="number"
                          min="0.000001"
                          step="any"
                          aria-label={`Target for ${name}, ${measure}`}
                          value={target}
                          onChange={(event) => setTarget(event.target.value)}
                          className="w-28 border rounded-lg px-2 py-1 text-right"
                        />
                      </form>
                    ) : (
                      formatGoalAmount(goal.measure, goal.target)
                    )}
                  </td>

                  <td className="p-3 text-right">
                    {formatGoalAmount(goal.measure, goal.current)}
                  </td>

                  <td className="p-3">
                    {goal.missing ? (
                      MISSING_MESSAGES[goal.missing]
                    ) : (
                      <div className="flex items-center gap-2">
                        <div className="w-24 h-2 bg-gray-200 rounded">
                          <div
                            className="h-2 bg-green-600 rounded"
                            style={{ width: `${Number(goal.percent)}%` }}
                          />
                        </div>
                        {formatNumber(goal.percent, 1)}%
                      </div>
                    )}
                  </td>

                  <td className="p-3 text-right">
                    {formatNumber(goal.shares_to_buy, 4)}
                  </td>

                  <td className="p-3 text-right">
                    {formatCurrency(goal.cost)}
                  </td>

                  <td className="p-3 text-right">
                    {formatNumber(goal.years_by_reinvesting, 1)}
                  </td>

                  <td className="p-3 text-right whitespace-nowrap">
                    {editingId === goal.id ? (
                      <>
                        <button
                          // Without a key, React turns the clicked Edit button
                          // into this one, and that click submits the form.
                          key="save"
                          type="submit"
                          form={`goal-${goal.id}`}
                          className="text-blue-600 hover:underline mr-3"
                        >
                          Save
                        </button>
                        <button
                          onClick={() => setEditingId(null)}
                          className="text-blue-600 hover:underline"
                        >
                          Cancel
                        </button>
                      </>
                    ) : (
                      <>
                        <button
                          key="edit"
                          onClick={() => startEditing(goal)}
                          aria-label={`Edit ${name}, ${measure}`}
                          className="text-blue-600 hover:underline mr-3"
                        >
                          Edit
                        </button>
                        <button
                          onClick={() =>
                            change(() => deleteGoal(accountId, goal.id, token))
                          }
                          aria-label={`Delete ${name}, ${measure}`}
                          className="text-red-600 hover:underline"
                        >
                          Delete
                        </button>
                      </>
                    )}
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
    </>
  );
}

import { GoalMeasure } from "@/lib/api";
import { formatCurrency, formatNumber } from "@/lib/format";

export const GOAL_MEASURES: { value: GoalMeasure; label: string }[] = [
  { value: "shares", label: "Number of shares" },
  { value: "value", label: "Market value ($)" },
  { value: "annual_income", label: "Dividends per year ($)" },
  { value: "reinvest_shares", label: "Shares bought by each dividend" },
];

export function goalMeasureLabel(measure: GoalMeasure): string {
  return (
    GOAL_MEASURES.find((item) => item.value === measure)?.label ?? measure
  );
}

export function formatGoalAmount(
  measure: GoalMeasure,
  amount: string | null
): string {
  return measure === "value" || measure === "annual_income"
    ? formatCurrency(amount)
    : formatNumber(amount, 4);
}

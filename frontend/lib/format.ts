type NumericValue = string | number | null | undefined;

const MISSING = "-";

const currencyFormat = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
});

function toNumber(value: NumericValue): number | null {
  if (value === null || value === undefined || value === "") {
    return null;
  }

  const number = Number(value);

  return Number.isFinite(number) ? number : null;
}

export function formatCurrency(value: NumericValue): string {
  const number = toNumber(value);

  return number === null ? MISSING : currencyFormat.format(number);
}

export function formatNumber(value: NumericValue, decimals = 2): string {
  const number = toNumber(value);

  return number === null
    ? MISSING
    : number.toLocaleString("en-US", {
        minimumFractionDigits: decimals,
        maximumFractionDigits: decimals,
      });
}

export function gainLossColor(value: NumericValue): string {
  const number = toNumber(value);

  if (number === null || number === 0) {
    return "";
  }

  return number > 0 ? "text-green-600" : "text-red-600";
}

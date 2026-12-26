import { Account } from "@/lib/api";

type AccountSelectorProps = {
  accounts: Account[];
  account: Account;
  onSelect: (id: string) => void;
};

function accountLabel(account: Account) {
  const owner = account.owner_name ? ` (${account.owner_name})` : "";
  const closed = account.closed_on ? " - closed" : "";

  return `${account.name}${owner}${closed}`;
}

export default function AccountSelector({
  accounts,
  account,
  onSelect,
}: AccountSelectorProps) {
  if (accounts.length === 1) {
    return (
      <p className="text-gray-600 mt-1">
        {accountLabel(account)}
      </p>
    );
  }

  return (
    <label className="flex items-center gap-2 text-gray-600 mt-2">
      Account
      <select
        value={account.id}
        onChange={(event) => onSelect(event.target.value)}
        className="bg-white text-gray-900 border rounded-lg px-3 py-2"
      >
        {accounts.map((item) => (
          <option key={item.id} value={item.id}>
            {accountLabel(item)}
          </option>
        ))}
      </select>
    </label>
  );
}

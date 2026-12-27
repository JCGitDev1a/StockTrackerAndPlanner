import { Account } from "@/lib/api";
import { formatAccountType } from "@/lib/format";

type AccountSelectorProps = {
  accounts: Account[];
  account: Account;
  onSelect: (id: string) => void;
};

function accountLabel(account: Account) {
  const details = [formatAccountType(account.account_type)];

  if (account.owner_name) {
    details.push(account.owner_name);
  }

  const closed = account.closed_on ? " - closed" : "";

  return `${account.name} (${details.join(", ")})${closed}`;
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

from typing import Literal

AccountType = Literal[
    "taxable",
    "ira",
    "roth_ira",
    "sep_ira",
    "401k",
    "roth_401k",
    "pension",
]
AccountCategory = Literal["taxable", "retirement"]
TaxTreatment = Literal["taxable", "tax_deferred", "roth"]

TAX_TREATMENT_BY_TYPE: dict[str, TaxTreatment] = {
    "taxable": "taxable",
    "ira": "tax_deferred",
    "sep_ira": "tax_deferred",
    "401k": "tax_deferred",
    "pension": "tax_deferred",
    "roth_ira": "roth",
    "roth_401k": "roth",
}

# Accounts stored as plain "retirement" count as retirement, but their tax
# treatment is unknown until the user picks a specific type.
UNSPECIFIED_RETIREMENT = "retirement"


def tax_treatment(account_type: str) -> TaxTreatment | None:
    return TAX_TREATMENT_BY_TYPE.get(account_type)


def types_in_category(category: AccountCategory) -> list[str]:
    if category == "taxable":
        return ["taxable"]

    return [
        account_type
        for account_type in TAX_TREATMENT_BY_TYPE
        if account_type != "taxable"
    ] + [UNSPECIFIED_RETIREMENT]


def types_with_tax_treatment(treatment: TaxTreatment) -> list[str]:
    return [
        account_type
        for account_type, value in TAX_TREATMENT_BY_TYPE.items()
        if value == treatment
    ]

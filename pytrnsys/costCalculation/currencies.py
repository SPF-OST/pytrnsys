"""Currencies of the cost calculation (pytrnsys_gui#658).

The cost calculation and its results are in EUR, as the costs computed in the simulations. An input in another currency
is converted when it is read. The default rates are the yearly means 2025 of the ECB euro reference rates (0.9370 CHF
and 1.1300 USD per EUR, table of the yearly means of the Bank of Finland, source ECB), the same as in pytrnsys_gui's
`data/ddck/Currencies_Library_SPF/currencies_nnc.ddck`: change both together.
"""

import typing as _tp

EUR = "EUR"
CHF = "CHF"
USD = "USD"

# Currency of a cost input that doesn't say: the cost calculation was in CHF before the currency was introduced.
LEGACY_CURRENCY = CHF

EUR_PER_UNIT: _tp.Mapping[str, float] = {
    EUR: 1,
    CHF: 1 / 0.9370,
    USD: 1 / 1.1300,
}


def getEurPerUnit(currency: str, exchangeRateToEur: _tp.Optional[float] = None) -> float:
    """EUR per unit of `currency`: `exchangeRateToEur` if given, the default rate otherwise."""
    if exchangeRateToEur is not None:
        if exchangeRateToEur <= 0:
            raise ValueError(f"The exchange rate of {currency} to EUR must be positive, not {exchangeRateToEur}.")
        return exchangeRateToEur

    currencyUpper = currency.upper()
    if currencyUpper not in EUR_PER_UNIT:
        known = ", ".join(EUR_PER_UNIT)
        raise ValueError(
            f"No default exchange rate for the currency {currency} (known: {known}): "
            f'set "exchangeRateToEur" (EUR per {currency}) in the "parameters" of the cost input.'
        )

    return EUR_PER_UNIT[currencyUpper]

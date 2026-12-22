import copy as _copy
import json as _json
import pathlib as _pl

import pytest as _pt

import pytrnsys.costCalculation as _cc
import pytrnsys.costCalculation.currencies as _cur
import pytrnsys.costCalculation.models.input as _input

_CONFIG_FILE_PATH = _pl.Path(__file__).parent / "data" / "input" / "costSolarIce_HpSplit.json"


def _createInput(**parameters) -> _input.Input:
    serialized = _copy.deepcopy(_json.loads(_CONFIG_FILE_PATH.read_text()))
    serialized["parameters"] = {**serialized["parameters"], **parameters}
    return _input.Input.from_dict(serialized)


def _getAmounts(config: _input.Input) -> list[float]:
    factors = [*(c for g in config.componentGroups for c in g.components), *config.yearlyCosts]
    parameters = config.parameters
    return [
        *(v for f in factors for v in (f.coeffs.offset.mean, f.coeffs.slope.mean, f.coeffs.slope.toUpperBound)),
        float(parameters.costElecFix.mean),
        float(parameters.costElecKWh.mean),
        float(parameters.costResidual.mean),
    ]


def _assertConverted(config: _input.Input, factor: float) -> None:
    inEur = config.toEur()
    expected = [a * factor for a in _getAmounts(config)]
    assert _getAmounts(inEur) == _pt.approx(expected)
    assert inEur.parameters.currency == _cur.EUR
    assert inEur.parameters.exchangeRateToEur is None


class TestCurrencies:
    def testAnInputWithoutCurrencyIsInChf(self) -> None:
        config = _createInput()

        assert config.parameters.currency == "CHF"
        _assertConverted(config, 1 / 0.9370)

    def testEurIsNotChanged(self) -> None:
        config = _createInput(currency="EUR")

        assert config.toEur() == config

    def testUsdHasADefaultRate(self) -> None:
        _assertConverted(_createInput(currency="USD"), 1 / 1.1300)

    def testARateOverridesTheDefault(self) -> None:
        _assertConverted(_createInput(currency="CHF", exchangeRateToEur=1.05), 1.05)

    def testAnotherCurrencyNeedsARate(self) -> None:
        _assertConverted(_createInput(currency="SEK", exchangeRateToEur=0.09), 0.09)

        with _pt.raises(ValueError, match="exchangeRateToEur"):
            _createInput(currency="SEK").toEur()

    def testTheRateMustBePositive(self) -> None:
        with _pt.raises(ValueError, match="positive"):
            _createInput(currency="SEK", exchangeRateToEur=0).toEur()

    def testConvertingTwiceConvertsOnce(self) -> None:
        inEur = _createInput().toEur()

        assert inEur.toEur() == inEur

    def testTheConfigIsReadInEur(self) -> None:
        config = _cc.createConfig(_CONFIG_FILE_PATH)

        assert config == _createInput().toEur()

# pylint: skip-file

import dataclasses as _dc
import dataclasses_jsonschema as _dcj
import typing as _tp

import pytrnsys.utils.uncertainFloat as _uf

from . import common as _common
from .. import currencies as _cur


@_dc.dataclass(
    frozen=True,
    eq=True,
)
class Input(_dcj.JsonSchemaMixin):
    componentGroups: _tp.Sequence["ComponentGroup"]
    yearlyCosts: _tp.Sequence["YearlyCost"]
    parameters: "Parameters"

    @property
    def variables(self) -> _tp.Iterable["Variable"]:
        yield from (c.variable for cg in self.componentGroups for c in cg.components)
        yield from (yc.variable for yc in self.yearlyCosts)
        yield self.parameters.qDemandVariable
        yield self.parameters.elFromGridVariable

    def toEur(self) -> "Input":
        """The same input with every amount of money in EUR (see `Parameters.currency`)."""
        factor = self.parameters.getEurPerUnit()
        if factor == 1:
            return _dc.replace(self, parameters=self.parameters.toEur())

        return Input(
            [_dc.replace(g, components=[c.scaled(factor) for c in g.components]) for g in self.componentGroups],
            [c.scaled(factor) for c in self.yearlyCosts],
            self.parameters.toEur(),
        )


@_dc.dataclass(frozen=True)
class Parameters(_dcj.JsonSchemaMixin):
    rate: float
    analysisPeriod: int
    qDemandVariable: "Variable"
    elFromGridVariable: "Variable"
    costElecFix: _uf.UncertainFloat
    costElecKWh: _uf.UncertainFloat
    increaseElecCost: float
    maintenanceRate: _uf.UncertainFloat
    costResidual: _uf.UncertainFloat
    lifetimeResVal: int
    cleanModeLatex: bool
    reportAuthor: str = "<not-set>"
    reportEmail: str = "<not-set>"
    # Currency of the amounts of money of the input (costs of the components and yearly costs, costElecFix,
    # costElecKWh, costResidual): "EUR", "CHF", "USD" or any other with `exchangeRateToEur`. The calculation and its
    # results are in EUR (pytrnsys_gui#658). Files without it are in CHF, as before the currency was introduced.
    currency: str = _cur.LEGACY_CURRENCY
    # EUR per unit of `currency`: needed for a currency without a default rate (`currencies.EUR_PER_UNIT`), and
    # overrides the default rate otherwise.
    exchangeRateToEur: _tp.Optional[float] = None

    def getEurPerUnit(self) -> float:
        return _cur.getEurPerUnit(self.currency, self.exchangeRateToEur)

    def toEur(self) -> "Parameters":
        factor = self.getEurPerUnit()
        if factor == 1 and self.currency == _cur.EUR:
            return self

        return _dc.replace(
            self,
            costElecFix=_uf.UncertainFloat.create(self.costElecFix) * factor,
            costElecKWh=_uf.UncertainFloat.create(self.costElecKWh) * factor,
            costResidual=_uf.UncertainFloat.create(self.costResidual) * factor,
            currency=_cur.EUR,
            exchangeRateToEur=None,
        )


@_dc.dataclass(frozen=True)
class ComponentGroup(_dcj.JsonSchemaMixin):
    name: str
    components: _tp.Sequence["Component"]


@_dc.dataclass(frozen=True)
class CostFactor(_dcj.JsonSchemaMixin):
    name: str
    coeffs: _common.LinearCoefficients
    variable: "Variable"

    def scaled(self, factor: float):
        coeffs = _common.LinearCoefficients(
            _uf.UncertainFloat.create(self.coeffs.offset) * factor,
            _uf.UncertainFloat.create(self.coeffs.slope) * factor,
        )
        return _dc.replace(self, coeffs=coeffs)


@_dc.dataclass(frozen=True)
class YearlyCost(CostFactor):
    pass


@_dc.dataclass(frozen=True)
class Component(CostFactor):
    lifetimeInYears: int


@_dc.dataclass(frozen=True)
class Variable(_dcj.JsonSchemaMixin):
    name: str
    unit: str

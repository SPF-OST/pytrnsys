"""Energy sources at the system boundary (pytrnsys_gui#657).

Ddcks declare what crosses the system boundary with

    @energysources(imp, WOODCHIP, :) = PFuel_kW

which becomes `ES_WOODCHIP_Pf_imp_<component>` (see `replaceTokens._common`). This module, run on the assembled
deck when `addAutomaticEnergySources` is on:

1. replaces the placeholder source `FUEL` of a multi-fuel component by the source the run config gives it
   (`energySource KK1 WOODCHIP`),
2. checks the declarations (known source, allowed direction, every `FUEL` resolved),
3. adds the totals `ES_<SOURCE>_Pf_<imp|exp>` [kW] of all known sources (0 if no ddck declares one, so that the
   conversion ddcks of `EnergySources_Library_SPF` can use all of them) and two printers: monthly the totals, the
   declarations and, for the declared sources only, the results of the conversion ddcks in the deck; hourly the
   same without the declarations (e.g. the costs of each source over a validation window shorter than a month).
   Printing only the declared sources keeps the deck below TRNSYS's limit of 750 printer inputs (`nMaxDescriptions`).
"""

import dataclasses as _dc
import re as _re
import typing as _tp

FUEL = "FUEL"
NONE = "NONE"  # `energySource HEATER1 NONE`: e.g. an electric heater, whose electricity the grid already counts

IMP = "imp"
EXP = "exp"

# Acronyms of the SPF naming convention for simulations (naming_convention.md, section 9.1), and the directions in
# which they can cross the boundary.
DIRECTIONS_BY_SOURCE: dict[str, tuple[str, ...]] = {
    "SOLAR": (IMP,),
    "SOLART": (IMP,),
    "SOLARPV": (IMP,),
    "GRID": (IMP, EXP),
    "GRID_PV": (EXP,),
    "GRID_CHP": (EXP,),
    "NG": (IMP,),
    "OIL": (IMP,),
    "LPG": (IMP,),
    "COAL": (IMP,),
    "LIGNITE": (IMP,),
    "WOODCHIP": (IMP,),
    "PELLET": (IMP,),
    "BIOGAS": (IMP,),
    "BIOOIL": (IMP,),
    "H2": (IMP,),
    "DH": (IMP, EXP),
    "WASTEHEAT": (IMP,),
    "OTHEREL": (IMP,),
    "OTHERTH": (IMP,),
    "DUMMY1": (IMP, EXP),
    "DUMMY2": (IMP, EXP),
    "DUMMY3": (IMP, EXP),
}

# Results of the conversion ddcks of EnergySources_Library_SPF, per source and overall (net cost ES_Cost_EURh =
# ES_CostImp_EURh of what is bought - ES_Rev_EURh of what is sold).
CONVERSION_SUFFIXES = ("Mfr_kgh", "PPE", "PPEtot", "CO2_kgh", "Cost_EURh")
OVERALL_RESULTS = ("ES_PPE", "ES_PPEtot", "ES_CO2_kgh", "ES_Cost_EURh", "ES_CostImp_EURh", "ES_Rev_EURh")

_N_VARIABLES_PER_LINE = 10

_DEFINITION_PATTERN = _re.compile(r"^\s*(?P<name>[A-Za-z_]\w*)\s*=")

_DECLARATION_PATTERN = _re.compile(
    r"^\s*(?P<name>ES_(?P<source>[A-Za-z0-9_]+?)_Pf_(?P<direction>imp|exp)_(?P<category>\w+))\s*=",
    _re.IGNORECASE,
)


@_dc.dataclass(frozen=True)
class Declaration:
    name: str
    source: str
    direction: str
    category: str


@_dc.dataclass
class EnergySourcesResult:
    lines: list[str]  # the deck with the fuels resolved
    generatedLines: list[str]  # to insert before the END of the deck
    declarations: list[Declaration]
    errors: list[str]
    warnings: list[str]


def getTotalName(source: str, direction: str) -> str:
    return f"ES_{source}_Pf_{direction}"


def readDeclarations(lines: _tp.Sequence[str]) -> list[Declaration]:
    declarations = []
    for line in lines:
        match = _DECLARATION_PATTERN.match(line)
        if not match:
            continue
        declarations.append(
            Declaration(
                match["name"],
                match["source"].upper(),
                match["direction"].lower(),
                match["category"],
            )
        )
    return declarations


def resolveFuels(lines: list[str], sourceByComponent: _tp.Mapping[str, str]) -> tuple[list[str], list[str], list[str]]:
    """Renames `ES_FUEL_Pf_<dir>_<component>` to the source the config gives the component.

    Returns the new lines, the errors and the warnings.
    """
    sourceByLowerComponent = {c.lower(): s.upper() for c, s in sourceByComponent.items()}

    errors = []
    renames = {}
    for declaration in readDeclarations(lines):
        if declaration.source != FUEL:
            continue
        source = sourceByLowerComponent.get(declaration.category.lower())
        if not source:
            errors.append(
                f"`{declaration.name}`: the component `{declaration.category}` burns a fuel chosen in the run config,"
                f" but there is no line `energySource {declaration.category} <source>`"
                f" (sources: {', '.join(DIRECTIONS_BY_SOURCE)}; {NONE}: not counted)."
            )
            continue
        if source == NONE:
            # Stays a defined variable (other equations may use it) but is not a declaration any more.
            renames[declaration.name] = f"NoES_FUEL_Pf_{declaration.direction}_{declaration.category}"
            continue
        renames[declaration.name] = f"ES_{source}_Pf_{declaration.direction}_{declaration.category}"

    usedComponents = {d.category.lower() for d in readDeclarations(lines) if d.source == FUEL}
    warnings = [
        f"`energySource {component} {source}` in the run config: no ddck of `{component}` declares the source FUEL."
        for component, source in sourceByComponent.items()
        if component.lower() not in usedComponents
    ]

    if not renames:
        return lines, errors, warnings

    pattern = _re.compile(r"\b(" + "|".join(_re.escape(n) for n in renames) + r")\b", _re.IGNORECASE)
    renamesByLowerName = {n.lower(): r for n, r in renames.items()}
    newLines = [pattern.sub(lambda m: renamesByLowerName[m.group(1).lower()], line) for line in lines]
    return newLines, errors, warnings


def checkDeclarations(declarations: _tp.Sequence[Declaration]) -> list[str]:
    errors = []
    for declaration in declarations:
        directions = DIRECTIONS_BY_SOURCE.get(declaration.source)
        if directions is None:
            errors.append(
                f"`{declaration.name}`: unknown energy source `{declaration.source}`"
                f" (sources: {', '.join(DIRECTIONS_BY_SOURCE)}; free ones: DUMMY1, DUMMY2, DUMMY3)."
            )
        elif declaration.direction not in directions:
            errors.append(
                f"`{declaration.name}`: the energy source `{declaration.source}` can only be"
                f" {' or '.join(directions)}, not {declaration.direction}."
            )
    return errors


def readDefinedNames(lines: _tp.Iterable[str]) -> set[str]:
    """Lower-case names of all equations and constants of the deck (TRNSYS names are case-insensitive)."""
    return {m.group("name").lower() for line in lines if (m := _DEFINITION_PATTERN.match(line))}


def createEnergySourcesLines(
    declarations: _tp.Sequence[Declaration],
    monthlyUnit: int,
    hourlyUnit: int,
    definedNames: _tp.AbstractSet[str] = frozenset(),
) -> list[str]:
    namesByTotal: dict[str, list[str]] = {}
    for declaration in declarations:
        total = getTotalName(declaration.source, declaration.direction)
        namesByTotal.setdefault(total, []).append(declaration.name)

    totals = [getTotalName(s, d) for s, directions in DIRECTIONS_BY_SOURCE.items() for d in directions]

    lines = [
        "***************************************************************\n",
        "**BEGIN Energy sources automatically generated from DDck files (@energysources)\n",
        "***************************************************************\n",
        "** totals at the system boundary [kW]; 0: no ddck declares the source\n",
        f"EQUATIONS {len(totals)}\n",
    ]
    for total in totals:
        names = namesByTotal.get(total)
        lines.append(f"{total} = {' + '.join(names) if names else '0'}\n")

    declaredTotals = [t for t in totals if t in namesByTotal]
    monthly, hourly = _getPrintedVariables(declarations, declaredTotals, definedNames)
    lines += _createPrinterLines("unitPrintES", monthlyUnit, "ENERGY_SOURCES_MO", "-1 !4 monthly integration", monthly)
    lines += _createPrinterLines("unitPrintES_h", hourlyUnit, "ENERGY_SOURCES_HR", "1 !4 hourly integration", hourly)
    return lines


def _getPrintedVariables(
    declarations: _tp.Sequence[Declaration], declaredTotals: _tp.Sequence[str], definedNames: _tp.AbstractSet[str]
) -> tuple[list[str], list[str]]:
    """Monthly: totals, declarations and conversion results of the declared sources; hourly: the same without the
    declarations."""
    declaredSources = list(dict.fromkeys(d.source.upper() for d in declarations))
    conversions = [
        name
        for source in declaredSources
        for suffix in CONVERSION_SUFFIXES
        if (name := f"ES_{source}_{suffix}").lower() in definedNames
    ]
    overall = [n for n in OVERALL_RESULTS if n.lower() in definedNames]

    monthly = [*declaredTotals, *(d.name for d in declarations), *conversions, *overall]
    hourly = [*declaredTotals, *conversions, *overall]
    return monthly, hourly


def _createPrinterLines(
    unitVariable: str, unit: int, fileName: str, intervalLine: str, variables: _tp.Sequence[str]
) -> list[str]:
    # TRNSYS reads lines of at most 1000 characters (maxFileWidth), so the inputs and labels are wrapped.
    allVariables = ["TIME", *variables]
    wrapped = [
        " ".join(allVariables[i : i + _N_VARIABLES_PER_LINE]) + "\n"
        for i in range(0, len(allVariables), _N_VARIABLES_PER_LINE)
    ]
    return [
        "CONSTANTS 1\n",
        f"{unitVariable}={unit}\n",
        f"ASSIGN temp\\{fileName}.Prt {unitVariable}\n",
        f"UNIT {unit} Type 46\n",
        "PARAMETERS 6\n",
        f"{unitVariable} !1: Logical unit number\n",
        "-1 !2: for monthly summaries\n",
        "1  !3: 1:print at absolute times\n",
        f"{intervalLine}\n",
        "1  !5 number of outputs to avoid integration\n",
        "1  !6 output number to avoid integration\n",
        f"INPUTS {len(variables) + 1}\n",
        *wrapped,
        "*******************************\n",
        *wrapped,
    ]


def addEnergySources(
    lines: list[str], sourceByComponent: _tp.Mapping[str, str], monthlyUnit: int, hourlyUnit: int
) -> EnergySourcesResult:
    """Resolves the fuels, checks the declarations and generates the totals and printers."""
    newLines, errors, warnings = resolveFuels(lines, sourceByComponent)
    declarations = readDeclarations(newLines)
    errors += checkDeclarations([d for d in declarations if d.source != FUEL])

    generated = (
        createEnergySourcesLines(declarations, monthlyUnit, hourlyUnit, readDefinedNames(newLines))
        if not errors
        else []
    )
    return EnergySourcesResult(newLines, generated, declarations, errors, warnings)

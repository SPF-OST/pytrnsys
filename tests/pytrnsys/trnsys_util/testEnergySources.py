import pytrnsys.trnsys_util.energySources as _es

_DECK = [
    "EQUATIONS 4\n",
    "ES_FUEL_Pf_imp_KK1 = KK1PFuel_kW\n",
    "ES_FUEL_Pf_imp_KK2 = KK2PFuel_kW\n",
    "ES_SOLAR_Pf_imp_COL1 = COL1IT_kW\n",
    "ES_GRID_PV_Pf_exp_GRID1 = GRID1PelExp\n",
    "EQUATIONS 1\n",
    "PFuelTot = ES_FUEL_Pf_imp_KK1 + es_fuel_pf_imp_kk2\n",
]


def _getEquation(lines, name):
    return next(l.strip() for l in lines if l.startswith(f"{name} ="))


def testResolvesFuelsAndSumsPerSource():
    result = _es.addEnergySources(list(_DECK), {"KK1": "WOODCHIP", "kk2": "biogas"}, 901, 902)

    assert not result.errors
    assert not result.warnings
    assert "ES_WOODCHIP_Pf_imp_KK1 = KK1PFuel_kW\n" in result.lines
    assert "ES_BIOGAS_Pf_imp_KK2 = KK2PFuel_kW\n" in result.lines
    assert "PFuelTot = ES_WOODCHIP_Pf_imp_KK1 + ES_BIOGAS_Pf_imp_KK2\n" in result.lines

    generated = result.generatedLines
    assert _getEquation(generated, "ES_WOODCHIP_Pf_imp") == "ES_WOODCHIP_Pf_imp = ES_WOODCHIP_Pf_imp_KK1"
    assert _getEquation(generated, "ES_SOLAR_Pf_imp") == "ES_SOLAR_Pf_imp = ES_SOLAR_Pf_imp_COL1"
    assert _getEquation(generated, "ES_GRID_PV_Pf_exp") == "ES_GRID_PV_Pf_exp = ES_GRID_PV_Pf_exp_GRID1"
    assert _getEquation(generated, "ES_NG_Pf_imp") == "ES_NG_Pf_imp = 0"
    assert _getEquation(generated, "ES_GRID_Pf_exp") == "ES_GRID_Pf_exp = 0"

    nTotals = sum(len(d) for d in _es.DIRECTIONS_BY_SOURCE.values())
    assert f"EQUATIONS {nTotals}\n" in generated
    assert "ASSIGN temp\\ENERGY_SOURCES_MO.Prt unitPrintES\n" in generated
    assert "ASSIGN temp\\ENERGY_SOURCES_HR.Prt unitPrintES_h\n" in generated


def testSumsSeveralComponentsOfOneSource():
    deck = ["ES_WOODCHIP_Pf_imp_KK1 = a\n", "ES_WOODCHIP_Pf_imp_SK2 = b\n"]

    result = _es.addEnergySources(deck, {}, 901, 902)

    expected = "ES_WOODCHIP_Pf_imp = ES_WOODCHIP_Pf_imp_KK1 + ES_WOODCHIP_Pf_imp_SK2"
    assert _getEquation(result.generatedLines, "ES_WOODCHIP_Pf_imp") == expected


def testErrorIfFuelNotChosen():
    result = _es.addEnergySources(list(_DECK), {"KK1": "WOODCHIP"}, 901, 902)

    assert len(result.errors) == 1
    assert "energySource KK2 <source>" in result.errors[0]
    assert not result.generatedLines


def testErrorIfUnknownSourceOrDirection():
    deck = ["ES_WOODCHIPS_Pf_imp_KK1 = a\n", "ES_NG_Pf_exp_KK2 = b\n"]

    result = _es.addEnergySources(deck, {}, 901, 902)

    assert len(result.errors) == 2
    assert "unknown energy source `WOODCHIPS`" in result.errors[0]
    assert "`NG` can only be imp, not exp" in result.errors[1]


def testWarningIfEnergySourceLineIsNotUsed():
    result = _es.addEnergySources(list(_DECK), {"KK1": "WOODCHIP", "KK2": "BIOGAS", "SK9": "PELLET"}, 901, 902)

    assert not result.errors
    assert len(result.warnings) == 1
    assert "energySource SK9 PELLET" in result.warnings[0]


def testTotalsAreNotTakenForDeclarations():
    generated = _es.addEnergySources(list(_DECK), {"KK1": "WOODCHIP", "KK2": "BIOGAS"}, 901, 902).generatedLines

    declarations = _es.readDeclarations(generated)

    assert not declarations


def testNoneIsNotCounted():
    deck = ["ES_FUEL_Pf_imp_HEATER1 = HEATER1PIn_kW\n", "x = ES_FUEL_Pf_imp_HEATER1\n"]

    result = _es.addEnergySources(deck, {"HEATER1": "NONE"}, 901, 902)

    assert not result.errors
    assert result.lines == ["NoES_FUEL_Pf_imp_HEATER1 = HEATER1PIn_kW\n", "x = NoES_FUEL_Pf_imp_HEATER1\n"]
    assert not result.declarations


def _getPrinterInputs(lines, fileName):
    start = lines.index(
        f"ASSIGN temp\\{fileName}.Prt {'unitPrintES' if fileName.endswith('MO') else 'unitPrintES_h'}\n"
    )
    inputsIndex = next(i for i in range(start, len(lines)) if lines[i].startswith("INPUTS"))
    separatorIndex = lines.index("*******************************\n", inputsIndex)
    inputLines = lines[inputsIndex + 1 : separatorIndex]
    assert all(len(l.split()) <= 10 for l in inputLines)
    labels = lines[separatorIndex + 1 : separatorIndex + 1 + len(inputLines)]
    assert labels == inputLines
    inputs = " ".join(inputLines).split()
    assert int(lines[inputsIndex].split()[1]) == len(inputs)
    return inputs


def testPrintsConversionResultsOfDeclaredSourcesOnly():
    conversionDdck = [
        "EQUATIONS 6\n",
        "ES_WOODCHIP_Mfr_kgh = ES_WOODCHIP_Pf_imp*3600/15600\n",
        "es_woodchip_ppe = ES_WOODCHIP_Pf_imp*0.2\n",
        "ES_NG_PPE = ES_NG_Pf_imp*1.1\n",
        "ES_GRID_PV_PPE = -ES_GRID_PV_Pf_exp*1.8\n",
        "ES_PPE = es_woodchip_ppe + ES_NG_PPE + ES_GRID_PV_PPE\n",
        "ES_CO2_kgh = 0\n",
    ]
    result = _es.addEnergySources(list(_DECK) + conversionDdck, {"KK1": "WOODCHIP", "KK2": "WOODCHIP"}, 901, 902)

    monthly = _getPrinterInputs(result.generatedLines, "ENERGY_SOURCES_MO")
    assert monthly == [
        "TIME",
        "ES_SOLAR_Pf_imp",
        "ES_GRID_PV_Pf_exp",
        "ES_WOODCHIP_Pf_imp",
        "ES_WOODCHIP_Pf_imp_KK1",
        "ES_WOODCHIP_Pf_imp_KK2",
        "ES_SOLAR_Pf_imp_COL1",
        "ES_GRID_PV_Pf_exp_GRID1",
        "ES_WOODCHIP_Mfr_kgh",
        "ES_WOODCHIP_PPE",
        "ES_GRID_PV_PPE",
        "ES_PPE",
        "ES_CO2_kgh",
    ]
    hourly = _getPrinterInputs(result.generatedLines, "ENERGY_SOURCES_HR")
    assert hourly == [
        "TIME",
        "ES_SOLAR_Pf_imp",
        "ES_GRID_PV_Pf_exp",
        "ES_WOODCHIP_Pf_imp",
        "ES_WOODCHIP_Mfr_kgh",
        "ES_WOODCHIP_PPE",
        "ES_GRID_PV_PPE",
        "ES_PPE",
        "ES_CO2_kgh",
    ]

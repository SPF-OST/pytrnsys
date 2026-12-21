import pytest as _pt

import pytrnsys.ddck.replaceTokens.defaultVisibility as _dv
import pytrnsys.ddck.replaceTokens.placeholders as _rtph
import pytrnsys.utils.result as _res


def _createDdck(numberOfParameters: str, numberOfInputs: str) -> str:
    return f"""\
UNIT 1 TYPE 46
PARAMETERS {numberOfParameters}
1 2
INPUTS {numberOfInputs}
a b
1 2
"""


def _replaceTokens(ddck: str) -> _res.Result[str]:
    result = _rtph.replaceTokensInString(ddck, "Comp", {}, _dv.DefaultVisibility.GLOBAL)
    return result


@_pt.mark.parametrize(
    ("numberOfParameters", "numberOfInputs", "expectedFirstLine"),
    [
        _pt.param(
            "1",
            "2",
            "The declared number of parameters (1) doesn't match the actual number of parameters (2):",
            id="parameters",
        ),
        _pt.param(
            "2",
            "1",
            "The declared number of inputs (1) doesn't match the actual number of inputs (2):",
            id="inputs",
        ),
    ],
)
def testWrongLiteralCountIsRejected(numberOfParameters: str, numberOfInputs: str, expectedFirstLine: str) -> None:
    ddck = _createDdck(numberOfParameters, numberOfInputs)

    result = _replaceTokens(ddck)

    assert _res.isError(result)
    actualFirstLine = _res.error(result).message.splitlines()[0]
    assert actualFirstLine == expectedFirstLine


@_pt.mark.parametrize(
    ("numberOfParameters", "numberOfInputs"),
    [
        _pt.param("2", "2", id="literal"),
        _pt.param("nPar", "nIn", id="variable"),
    ],
)
def testMatchingOrVariableCountIsAccepted(numberOfParameters: str, numberOfInputs: str) -> None:
    ddck = _createDdck(numberOfParameters, numberOfInputs)

    result = _replaceTokens(ddck)

    assert _res.value(result) == ddck


def testHashIsReplacedByCount() -> None:
    ddck = _createDdck("#", "#")

    result = _replaceTokens(ddck)

    expectedDdck = _createDdck("2", "2")
    assert _res.value(result) == expectedDdck

import pytest as _pt

import pytrnsys.ddck.parse.parse as _parse
import pytrnsys.utils.result as _res

_VALID_STATEMENTS = [
    "DFQ 1",
    "DFQ 2",
    "DFQ 3",
    "DFQ solverIntegration",
    "EQSOLVER 0",
    "EQSOLVER 1",
    "EQSOLVER 2",
    "EQSOLVER solverEquation",
    "SOLVER 0",
    "SOLVER 1",
    "SOLVER 0 1 1",
    "SOLVER solverStatement minRelaxFactor maxRelaxFactor",
]

_INVALID_STATEMENTS = [
    "DFQ 0",
    "DFQ 4",
    "DFQ 12",
    "EQSOLVER 3",
    "SOLVER 2",
    "SOLVER 10",
]


@_pt.mark.parametrize("statement", _VALID_STATEMENTS)
def testDocumentedValueIsAccepted(statement: str) -> None:
    result = _parse.parseDdck(f"{statement}\n")

    assert not _res.isError(result)


@_pt.mark.parametrize("statement", _INVALID_STATEMENTS)
def testUndocumentedValueIsRejected(statement: str) -> None:
    result = _parse.parseDdck(f"{statement}\n")

    assert _res.isError(result)

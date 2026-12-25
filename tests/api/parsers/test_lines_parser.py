import logging

import pytest

from custom_components.metro_sp.api import MetroSPApiClientError
from custom_components.metro_sp.api.parsers import parse_lines
from custom_components.metro_sp.models import MetroSPLine

from ...conftest import LINE_1, LINE_8


def test_the_lines():
    assert parse_lines({"Data": [LINE_1, LINE_8]}) == [
        MetroSPLine(
            code=1,
            color_name="Azul",
            color_hex="#0455A1",
            status_code="OperacaoNormal",
            status_label="Operação Normal",
            status_color="verde",
            description="Linha operando normalmente.",
        ),
        MetroSPLine(
            code=8,
            color_name="Diamante",
            color_hex="#97A098",
            status_code="VelocidadeReduzida",
            status_label="Velocidade Reduzida",
            status_color="amarelo",
            description=None,
        ),
    ]


def test_no_lines():
    assert parse_lines({"Data": []}) == []


@pytest.mark.parametrize(
    "line",
    [
        {"Code": 1},
        {**dict.fromkeys(LINE_1), "Code": 1},
        {**dict.fromkeys(LINE_1, ""), "Code": 1},
    ],
)
def test_a_missing_field_is_none(line):
    assert parse_lines({"Data": [line]}) == [
        MetroSPLine(
            code=1,
            color_name=None,
            color_hex=None,
            status_code=None,
            status_label=None,
            status_color=None,
            description=None,
        )
    ]


def test_a_mistyped_field_only_affects_itself(caplog):
    caplog.set_level(logging.DEBUG)
    broken = {**LINE_1, "ColorName": 7, "StatusColor": ["private"]}
    [first, second, third] = parse_lines(
        {"Data": [broken, {**broken, "Code": 2}, LINE_8]}
    )
    assert (first.color_name, first.status_color) == (None, None)
    assert first.status_label == second.status_label == "Operação Normal"
    assert third.color_name == "Diamante"
    assert caplog.messages == [
        "Ignored fields that are not text: ['ColorName', 'StatusColor']"
    ]


def test_an_item_without_a_code_is_skipped(caplog):
    caplog.set_level(logging.DEBUG)
    items = [None, {**LINE_1, "Code": "1"}, LINE_8]
    assert [line.code for line in parse_lines({"Data": items})] == [8]
    assert caplog.messages == ["Skipped 2 lines without a numeric Code"]


@pytest.mark.parametrize(
    "payload",
    [
        None,
        "text",
        [],
        {},
        {"Data": None},
        {"Data": {}},
        {"Data": [None]},
        {"Data": [{}, {**LINE_1, "Code": "1"}, {**LINE_1, "Code": True}]},
    ],
)
def test_an_unexpected_payload(payload):
    with pytest.raises(MetroSPApiClientError, match="Failed to parse"):
        parse_lines(payload)

"""
Tests for how the gui takes signed number configuration values.
"""

from unittest import mock

import pytest

from core.api.grpc.wrappers import ConfigOption, ConfigOptionType
from core.gui import validation
from core.gui.widgets import ConfigFrame

SIGNED_ENTRIES = [validation.IntEntry, validation.FloatEntry]


def typed(entry: type, text: str) -> bool:
    return entry.is_valid(object.__new__(entry), text)


def submit(option_type: ConfigOptionType, text: str) -> dict[str, str]:
    frame = object.__new__(ConfigFrame)
    frame.config = {"x": ConfigOption(name="x", value="0", label="X", type=option_type)}
    frame.values = {"x": mock.Mock(get=mock.Mock(return_value=text))}
    return frame.parse_config()


@pytest.mark.parametrize("entry", SIGNED_ENTRIES)
@pytest.mark.parametrize("text", ["-", "+", "-3"])
def test_signed_entry_takes_a_sign_before_the_digits(entry: type, text: str):
    assert typed(entry, text)


@pytest.mark.parametrize(
    "entry", [validation.PositiveIntEntry, validation.PositiveFloatEntry]
)
def test_positive_entry_refuses_a_sign(entry: type):
    assert not typed(entry, "-")


@pytest.mark.parametrize(
    "option_type,text",
    [(ConfigOptionType.FLOAT, "-2.5"), (ConfigOptionType.INT32, "-3")],
)
def test_negative_value_is_submitted(option_type: ConfigOptionType, text: str):
    assert submit(option_type, text) == {"x": text}


@pytest.mark.parametrize(
    "option_type", [ConfigOptionType.FLOAT, ConfigOptionType.INT32]
)
@pytest.mark.parametrize("text", ["-", "+"])
def test_lone_sign_is_refused_on_submit(option_type: ConfigOptionType, text: str):
    with pytest.raises(ValueError, match=r"X value .* is not a number"):
        submit(option_type, text)

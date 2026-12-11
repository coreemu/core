"""
Tests for the emane xml files core writes.
"""

from pathlib import Path
from unittest import mock

import pytest
from lxml import etree

from core.emulator.sessionconfig import SessionConfig
from core.xml import emanexml


def write_platform_file(directory: Path, config: dict[str, str]) -> str:
    node = mock.MagicMock(server=None)
    node.session.directory = directory
    node.session.options = SessionConfig(config)
    emanexml.create_node_file(node, etree.Element("platform"), "platform", "p.xml")
    return (directory / "p.xml").read_text()


@pytest.mark.parametrize(
    "config,prefix",
    [
        ({}, "/usr"),
        ({"emane_prefix": "/usr/local"}, "/usr/local"),
        ({"emane_prefix": "/opt/emane/"}, "/opt/emane"),
    ],
)
def test_doctype_follows_emane_prefix(
    tmp_path: Path, config: dict[str, str], prefix: str
):
    text = write_platform_file(tmp_path, config)

    dtd = f"file://{prefix}/share/emane/dtd/platform.dtd"
    assert f'<!DOCTYPE platform SYSTEM "{dtd}">' in text

"""
Tests for how the emane link monitor holds its control port clients.

Each control port client holds a socket, a pipe and a reader thread until it is
stopped, so a client the monitor does not keep must be stopped, or a large
session runs out of file descriptors.
"""

from unittest import mock

import pytest

from core.emane import linkmonitor
from core.emane.linkmonitor import EmaneClient, EmaneLinkMonitor


class ControlPortError(Exception):
    pass


def manifest(model: str) -> dict[int, list[tuple[int, str, str]]]:
    components = [(0, "phy", "phy"), (7, "mac", model)]
    return {1: components}


@pytest.fixture
def shell():
    fake = mock.MagicMock()
    fake.ControlPortException = ControlPortError
    with mock.patch.object(linkmonitor, "shell", fake):
        yield fake


@pytest.fixture
def rfpipe():
    with mock.patch.object(EmaneClient, "handle_rfpipe") as handle:
        yield handle


def initialize(shell, *clients) -> EmaneLinkMonitor:
    shell.ControlPortClient.side_effect = clients
    monitor = EmaneLinkMonitor(mock.MagicMock())
    addresses = [(f"10.0.0.{i}", 47000) for i in range(len(clients))]
    with mock.patch.object(monitor, "get_addresses", return_value=addresses):
        monitor.initialize()
    return monitor


def test_client_with_nems_is_kept(shell, rfpipe):
    client = mock.MagicMock()
    client.getManifest.return_value = manifest(linkmonitor.EMANE_RFPIPE)

    monitor = initialize(shell, client)

    assert [kept.client for kept in monitor.clients] == [client]
    client.stop.assert_not_called()


def test_client_without_nems_is_stopped(shell):
    client = mock.MagicMock()
    client.getManifest.return_value = manifest("unknownmaclayer")

    monitor = initialize(shell, client)

    assert monitor.clients == []
    client.stop.assert_called_once()


def test_client_failing_setup_is_stopped_and_skipped(shell, rfpipe):
    failing = mock.MagicMock()
    failing.getManifest.side_effect = ControlPortError("connection lost")
    working = mock.MagicMock()
    working.getManifest.return_value = manifest(linkmonitor.EMANE_RFPIPE)

    monitor = initialize(shell, failing, working)

    failing.stop.assert_called_once()
    assert [kept.client for kept in monitor.clients] == [working]
    working.stop.assert_not_called()


def test_client_failing_setup_stops_its_transport_and_raises(shell):
    client = mock.MagicMock()
    client.getManifest.side_effect = ValueError("bad manifest")
    shell.ControlPortClient.return_value = client

    with pytest.raises(ValueError):
        EmaneClient("10.0.0.1", 47000)

    client.stop.assert_called_once()

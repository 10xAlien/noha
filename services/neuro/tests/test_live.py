"""All pytest cases replace the LSL backend. Direct execution tests synthetic loopback only."""

import socket
from dataclasses import dataclass, replace
from time import monotonic, sleep

import numpy as np
import pytest
from noha import live

NAME = "noha-test-synthetic"


@dataclass
class Info:
    name: str = NAME
    uid: str = "fixture"
    source_id: str = NAME
    hostname: str = socket.gethostname()
    stype: str = "EEG"
    n_channels: int = 5
    sfreq: float = 256
    dtype: object = np.float32
    labels: tuple[str, ...] = ("EEG_TP10", "AF8", "AUX", "EEG_AF7", "TP9")
    units: tuple[str, ...] = ("V", "mV", "other", "µV", "microvolts")
    kinds: tuple[str, ...] | None = None

    def get_channel_names(self):
        return list(self.labels)

    def get_channel_units(self):
        return list(self.units)

    def get_channel_types(self):
        return list(self.kinds) if self.kinds else None


class Fake:
    """Capture from an artificial clock and signals with known per-channel amplitudes."""

    def __init__(self):
        self.info = Info()
        self.matches = [self.info]
        self.now = 100.0
        self.index = self.skew = self.delay = self.flushes = self.connections = 0
        self.mutate = lambda x, t: (x, t)
        self.closed = False

    def resolve_streams(self, *, name, minimum, timeout):
        assert name == NAME and minimum == 2 and timeout > 0
        return self.matches

    def StreamInlet(self, selected, *, recover, max_buffered):
        assert not recover and 0 < max_buffered <= 2
        self.connections += 1
        return self

    def open_stream(self, *, timeout):
        assert timeout > 0

    def get_sinfo(self, *, timeout):
        return self.info

    def local_clock(self):
        return self.now

    def flush(self):
        self.flushes += 1
        return 0

    def close_stream(self):
        self.closed = True

    def pull_chunk(self, *, timeout, max_samples):
        assert 0 < timeout <= 0.5
        t = (self.index + np.arange(max_samples)) / self.info.sfreq
        stamps = 100 + t + self.skew
        self.index += max_samples
        self.now = 100 + t[-1] + self.delay
        signal = np.sin(2 * np.pi * 10 * t)
        x = signal[:, None] * np.array([40e-6, 20e-3, 1e9, 10, 30])
        return self.mutate(x, stamps)


@pytest.fixture(autouse=True)
def fake(monkeypatch):
    # No test may discover or connect to an existing LSL outlet.
    monkeypatch.delenv("NOHA_LIVE_MUSE_UV", raising=False)
    monkeypatch.delenv("NOHA_LIVE_MUSE_ZERO", raising=False)
    source = Fake()
    monkeypatch.setattr(live, "_backend", lambda: source)
    return source


@pytest.mark.parametrize("name", ["", "   ", "*", "x' or 'a", "foo\nbar"])
def test_explicit_name_only(fake, name):
    with pytest.raises(live.LiveError), live.open_stream(name):
        pytest.fail("invalid name accepted")
    assert fake.connections == 0


@pytest.mark.parametrize("count", [0, 2])
def test_unique_source_required(fake, count):
    fake.matches *= count
    with pytest.raises(live.LiveError), live.open_stream(NAME):
        pytest.fail("missing or ambiguous source accepted")
    assert fake.connections == 0


@pytest.mark.parametrize(
    "field,value",
    [
        ("hostname", "remote.invalid"),
        ("stype", "PPG"),
        ("source_id", ""),
        ("uid", ""),
        ("uid", "   "),
        ("sfreq", 0),
        ("sfreq", 255.5),
        ("sfreq", float("nan")),
        ("dtype", np.int16),
    ],
)
def test_unapproved_source_rejected_before_connecting(fake, field, value):
    setattr(fake.info, field, value)
    with pytest.raises(live.LiveError), live.open_stream(NAME):
        pytest.fail("unexpected inlet")
    assert fake.connections == 0


@pytest.mark.parametrize(
    "change",
    [
        {"units": ()},
        {"units": ("V", "V", "V", "0", "V")},
        {"units": ("V", "V", "V", "MV", "V")},
        {"labels": ("TP9", "T9", "TP10", "AF7", "AF8")},
        {"labels": ("TP9", "T10", "AUX", "AF7", "AF8")},
        {"labels": ("TP9", "TP10", "AUX", "AF7", "AF7")},
        {"kinds": ("PPG", "EEG", "AUX", "EEG", "EEG")},
        {"uid": "new-session"},
        {"dtype": np.float64},
    ],
)
def test_incomplete_or_changed_metadata_closes_inlet(fake, change):
    fake.info = replace(fake.info, **change)
    with pytest.raises(live.LiveError), live.open_stream(NAME):
        pytest.fail("invalid source accepted")
    assert fake.closed


@pytest.mark.parametrize("rate", [160, 256, 512])
def test_volts_order_resampling_and_capture_lengths(fake, rate):
    fake.info.sfreq = rate
    with live.open_stream(NAME) as stream:
        for seconds in (4.5, 1.5, 1, 2):
            data = stream.read(seconds, fresh=seconds == 4.5)
            assert data.shape == (4, int(seconds * 160)) and data.dtype == np.float64
            assert monotonic() - stream.captured_at < 0.5
            np.testing.assert_allclose(
                np.ptp(data[:, 20:-20], axis=1) * 1e6, [20, 40, 60, 80], rtol=0.01
            )
    assert fake.flushes == 1 and fake.closed
    with pytest.raises(live.LiveError):
        stream.read(1)


def test_cross_block_loss_cannot_be_silently_recovered(fake):
    with live.open_stream(NAME) as stream:
        stream.read(1.5)
        fake.index += 1
        with pytest.raises(live.LiveError, match="gap"):
            stream.read(1.5, fresh=False)
        assert fake.closed and not stream.captured_at


def test_fresh_flush_rejects_pre_prompt_samples(fake):
    fake.info.sfreq = 160
    fake.index = -12
    with live.open_stream(NAME) as stream:
        data = stream.read(1.5)
        assert fake.index == 240
        assert abs(data[0, 0]) < 1e-12


def test_fresh_flush_never_reuses_the_previous_end_sample(fake):
    with live.open_stream(NAME) as stream:
        stream.read(0.5)
        fake.index -= 1  # Last timestamp equals the next prompt's clock.
        stream.read(0.5)
        assert fake.index == 256


def test_rate_drift_across_half_second_captures_closes_input(fake):
    # Each capture differs by under 10 ms. Their cumulative error exceeds 20 ms.
    fake.mutate = lambda x, t: (x, 100 + (t - 100) * 0.98)
    with live.open_stream(NAME) as stream:
        stream.read(0.5)
        stream.read(0.5, fresh=False)
        with pytest.raises(live.LiveError, match="clock drift"):
            stream.read(0.5, fresh=False)
        assert fake.closed and not stream.captured_at


def unitless(fake, monkeypatch, *, zero=0):
    monkeypatch.setenv("NOHA_LIVE_MUSE_UV", NAME)
    monkeypatch.setenv("NOHA_LIVE_MUSE_ZERO", str(zero))
    fake.info.units = ()

    def signal(x, t):
        # Exact microvolts in the fixture's original order, including a discarded AUX.
        return x * np.array([1e6, 1e3, 1, 1, 1]) + zero, t

    fake.mutate = signal


@pytest.mark.parametrize("zero", [0, 825])
def test_named_unitless_muse_requires_verified_microvolts(fake, monkeypatch, zero):
    unitless(fake, monkeypatch, zero=zero)
    with live.open_stream(NAME) as stream:
        assert stream.profile == f"AF7/AF8/TP9/TP10/256/unitless-uV/{zero}"
        data = stream.read(0.5)
        np.testing.assert_allclose(
            np.ptp(data[:, 10:-10], axis=1) * 1e6, [20, 40, 60, 80], rtol=0.01
        )
        assert abs(data.mean()) < 0.1e-6


@pytest.mark.parametrize(
    "outlet,zero", [(NAME, None), (None, "825"), ("other", "0"), (NAME, "auto")]
)
def test_unitless_config_must_be_explicit_before_discovery(fake, monkeypatch, outlet, zero):
    if outlet:
        monkeypatch.setenv("NOHA_LIVE_MUSE_UV", outlet)
    if zero:
        monkeypatch.setenv("NOHA_LIVE_MUSE_ZERO", zero)
    with pytest.raises(live.LiveError), live.open_stream(NAME):
        pytest.fail("incomplete or ambiguous source accepted")
    assert fake.connections == 0


@pytest.mark.parametrize(
    "change",
    [
        {"sfreq": 160},
        {"labels": ("T10", "AF8", "AUX", "AF7", "T9")},
        {"units": ("", "", "", "", "V")},
        {"units": ("uV",) * 5},
    ],
)
def test_unitless_override_never_overwrites_metadata(fake, monkeypatch, change):
    unitless(fake, monkeypatch)
    fake.info = replace(fake.info, **change)
    fake.matches = [fake.info]
    with pytest.raises(live.LiveError), live.open_stream(NAME):
        pytest.fail("conflicting metadata accepted")
    assert fake.closed


@pytest.mark.parametrize("zero,raw", [(0, -825), (0, 825), (825, 0), (825, 1650)])
def test_unitless_muse_clipping_refuses_the_entire_capture(fake, monkeypatch, zero, raw):
    unitless(fake, monkeypatch, zero=zero)
    signal = fake.mutate

    def clipped(x, t):
        values, t = signal(x, t)
        values[0, 1] = raw
        return values, t

    fake.mutate = clipped
    with (
        live.open_stream(NAME) as stream,
        pytest.raises(live.LiveError, match="voltage limits"),
    ):
        stream.read(0.5)
    assert fake.closed


def test_unitless_muse_rejects_a_large_residual_offset(fake, monkeypatch):
    unitless(fake, monkeypatch)
    signal = fake.mutate
    fake.mutate = lambda x, t: (signal(x, t)[0] + 600, t)
    with live.open_stream(NAME) as stream, pytest.raises(live.LiveError, match="offset"):
        stream.read(0.5)
    assert fake.closed


@pytest.mark.parametrize("delay,skew", [(0.51, 0), (0, 0.1), (0, -1)])
def test_delayed_or_future_samples_close_input(fake, delay, skew):
    fake.delay, fake.skew = delay, skew
    with live.open_stream(NAME) as stream, pytest.raises(live.LiveError):
        stream.read(1)
    assert fake.closed


@pytest.mark.parametrize(
    "mutate",
    [
        lambda x, t: (x[:0], t[:0]),
        lambda x, t: (x.tolist(), t),
        lambda x, t: (x.astype(np.complex128), t),
        lambda x, t: (x[:, :3], t),
        lambda x, t: (x, t[::-1]),
        lambda x, t: (x, t * np.nan),
        lambda x, t: (x, np.full_like(t, t[-1])),
        lambda x, t: (x, t + (t >= 100.05) / 256),
        lambda x, t: (x * np.nan, t),
        lambda x, t: (x * 0, t),
        lambda x, t: (x * 1000, t),
    ],
)
def test_bad_contact_loss_and_malformed_packets_fail_closed(fake, mutate):
    fake.mutate = mutate
    with live.open_stream(NAME) as stream, pytest.raises(live.LiveError):
        stream.read(1)
    assert fake.closed


def _synthetic_loopback():
    """Optional direct invocation only. Guard the inlet against *any* other outlet."""
    from threading import Thread
    from uuid import uuid4

    token = uuid4().hex
    live._LOOPBACK += f"SessionID = {token}\n"
    backend = live._backend()
    info = backend.StreamInfo(token, "EEG", 4, 256, "float32", token)
    info.set_channel_names(["TP9", "AF7", "AF8", "TP10"])
    info.set_channel_units("uV")
    outlet = backend.StreamOutlet(info)
    uid = outlet.get_sinfo().uid
    constructor = backend.StreamInlet

    def guarded(selected, **kwargs):
        if not uid or (selected.name, selected.source_id, selected.uid) != (token, token, uid):
            raise RuntimeError("Only the synthetic test outlet is allowed")
        return constructor(selected, **kwargs)

    backend.StreamInlet = guarded
    with live.open_stream(token) as stream:

        def push():
            start = backend.local_clock()
            for chunk in range(40):
                times = (np.arange(32) + chunk * 32) / 256
                sleep(max(0, start + times[-1] - backend.local_clock()))
                values = np.sin(times[:, None] * [40, 50, 60, 70]) * 25
                outlet.push_chunk(values.astype(np.float32), timestamp=start + times)

        producer = Thread(target=push, daemon=True)
        producer.start()
        try:
            for slot in range(3):
                data = stream.read(1.5, fresh=slot == 0)
                assert data.shape == (4, 240)
                np.testing.assert_allclose(np.ptp(data, axis=1) * 1e6, 50, rtol=0.03)
        finally:
            producer.join(timeout=6)
    print("Synthetic local LSL challenge slots passed")


if __name__ == "__main__":
    _synthetic_loopback()

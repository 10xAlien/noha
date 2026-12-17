"""Longer day-one enrollment. Every subsequent decision still uses a single minute."""

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from ml.train.phase import spectra

from .coherence import features as multitaper
from .crossday import EPOCHS, MIN_CLEAN, channel_checks
from .encoder import WINDOW, Matrix, normalize
from .longitudinal import SPATIAL, features
from .margin import WEIGHTS, MarginEncoder

CUTOFF = 0.92


def quality(pair: Matrix) -> NDArray[np.bool_]:
    """Day one has twice the enrollment duration and the same required clean fraction."""
    if (
        pair.shape != (2, 4, 2 * EPOCHS * WINDOW)
        or pair.dtype.kind != "f"
        or not np.isfinite(pair).all()
        or np.array_equal(pair[0], pair[1])
    ):
        raise ValueError("Expected two distinct 120-second conditions")
    return np.concatenate([channel_checks(part) for part in np.split(pair, 2, axis=-1)])


@dataclass(frozen=True, repr=False)
class ExtendedEncoder:
    model: MarginEncoder

    def _pool(self, values: Matrix, *, enrollment: bool) -> Matrix:
        """Trim extreme values component-wise across clean enrollment epochs."""
        k = int(len(values) * 0.16) if enrollment else 0
        return normalize(np.sort(values, axis=0)[k : len(values) - k].mean(axis=0))

    def enroll(self, pair: Matrix) -> Matrix:
        """Give each session one unit vector without joining separate first-day sessions."""
        mask = quality(pair).all(axis=1)
        if mask.sum() < 2 * MIN_CLEAN:
            raise ValueError("Too little usable enrollment signal")
        return self._transform(pair[..., np.repeat(mask, WINDOW)], enrollment=True)

    def _transform(self, cleaned: Matrix, *, enrollment: bool) -> Matrix:
        base = self.model.base
        hann = base.high_resolution
        joint = hann.base
        opened = features(cleaned[0], "open")
        closed = features(cleaned[1], "closed")
        spatial: list[Matrix] = []
        temporal: list[Matrix] = []
        for view, x in (
            (joint.paired, 0.4 * opened + 0.6 * closed),
            (joint.opened, opened),
            (joint.closed, closed),
        ):
            spatial.append(view.spatial.project(x[:, :SPATIAL]))
            temporal.append(view.temporal.project(x[:, SPATIAL:]))
        views = spatial + temporal
        _, coherence, lag = multitaper(cleaned)
        for (first, second), (a, b) in ((base.coherence, coherence), (base.lag, lag)):
            views.extend((first.project(0.4 * a + 0.6 * b), second.project(b)))
        for projections, rows in zip((hann.shape, hann.phase), spectra(cleaned), strict=True):
            views.extend(p.project(v) for p, v in zip(projections, rows, strict=True))
        return np.concatenate(
            [
                np.sqrt(w) * self._pool(x, enrollment=enrollment)
                for w, x in zip(WEIGHTS, views, strict=True)
            ]
        )

    def embed(self, paired: Matrix) -> Matrix:
        return self.model.embed(paired)

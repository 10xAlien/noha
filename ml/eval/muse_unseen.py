"""Leave each HEROIC participant out of the shared fit and all issued vaults."""

import json
from typing import Any

from noha.encoder import Matrix
from noha.muse import MuseEncoder
from noha.muse_consensus import ConsensusMuse
from noha.muse_guard import GuardedMuse

from data import heroic, muse
from ml.eval.muse import (
    PEOPLE,
    RETURNS,
    RUNS,
    Version,
    enroll,
    parse_study,
    probe,
)
from ml.eval.recovery import recover_probe


def report(version: Version = Version.CONSENSUS) -> dict[str, Any]:
    version.check()
    encoder = {
        Version.CONSENSUS: ConsensusMuse,
        Version.PREVIOUS: GuardedMuse,
        Version.ORIGINAL: MuseEncoder,
    }[version]
    pairs = dict(zip(PEOPLE, muse.development(), strict=True))
    hits = [0] * RUNS
    total = usable = 0
    for excluded in PEOPLE:
        remaining = tuple(i for i in PEOPLE if i != excluded)
        model = encoder.fit([pairs[i] for i in remaining])
        probes: list[Matrix] = []
        for visit in RETURNS:
            if len(heroic.days(excluded)) < visit:
                continue
            for x in version.load(excluded, visit):
                total += 1
                sample = probe(model, x)
                if sample is not None:
                    probes.append(sample)
        if not probes:
            continue
        usable += len(probes)
        for k, gallery in enumerate(enroll(version, model, remaining)):
            for sample in probes:
                for row in gallery.values():
                    hits[k] += int(recover_probe(row.reopen(), row.device, sample))
    if total != 40:
        raise ValueError("Unexpected return roster")
    return {
        "scope": "HEROIC visits 4 and 5. Exclude the probe wearer from each fit and enrollment. Same study population used for development.",
        **version.control_protocol(),
        "folds": len(PEOPLE),
        "readings": total,
        "usable": usable,
        "comparisons_per_run": total * (len(PEOPLE) - 1),
        "reaching_gate_per_run": usable * (len(PEOPLE) - 1),
        "other_verified": hits,
    }


if __name__ == "__main__":
    study, _ = parse_study(__doc__)
    result = report(study)
    study.output("-unseen").write_text(json.dumps(result, indent=2) + "\n")
    print(result)
    if any(result["other_verified"]):
        raise SystemExit("A non-enrolled participant signed")

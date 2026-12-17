"""Leave each HEROIC participant out of the shared fit and all issued vaults."""

import json

from noha.muse_guard import GuardedMuse

from data import heroic, muse
from ml.eval.muse import (
    LOCK,
    OUTPUT,
    PEOPLE,
    RETURNS,
    RUNS,
    enroll,
    guard_protocol,
    protocol,
)
from ml.eval.recovery import recover_probe


def report() -> dict:
    if (
        json.loads(LOCK.read_text()) != protocol()
        or json.loads(LOCK.with_name("muse-v2.json").read_text()) != guard_protocol()
    ):
        raise ValueError("Restore the pinned model")
    pairs = dict(zip(PEOPLE, muse.development(), strict=True))
    hits = [0] * RUNS
    total = usable = 0
    for excluded in PEOPLE:
        remaining = tuple(i for i in PEOPLE if i != excluded)
        model = GuardedMuse.fit([pairs[i] for i in remaining])
        probes = []
        for visit in RETURNS:
            if len(heroic.days(excluded)) < visit:
                continue
            for x in muse.load(excluded, visit):
                total += 1
                try:
                    probes.append(model.probe(x))
                except ValueError as exc:
                    if str(exc) not in (
                        "Insufficient clean Muse EEG",
                        "Inconsistent Muse signal",
                        "Outside Muse signal support",
                    ):
                        raise
        if not probes:
            continue
        usable += len(probes)
        for k, gallery in enumerate(enroll(model, remaining, paired=False)):
            for sample in probes:
                for row in gallery.values():
                    hits[k] += int(recover_probe(row.reopen(), row.device, sample))
    if total != 40:
        raise ValueError("Unexpected return roster")
    return {
        "scope": "HEROIC visits 4 and 5. Exclude the probe wearer from each fit and enrollment. Same study population used for development.",
        "guard": guard_protocol(),
        "folds": len(PEOPLE),
        "readings": total,
        "usable": usable,
        "comparisons_per_run": total * (len(PEOPLE) - 1),
        "reaching_gate_per_run": usable * (len(PEOPLE) - 1),
        "other_verified": hits,
    }


if __name__ == "__main__":
    result = report()
    OUTPUT.with_name("muse-unseen.local.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result)
    if any(result["other_verified"]):
        raise SystemExit("A non-enrolled participant signed")

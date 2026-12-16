"""Run explicitly in the optional environment with python -m unittest ml.deep.checks."""

import json
import math
import unittest

import numpy as np
import torch

from ml.deep import experiment as deep


class DeepChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        torch.set_num_threads(1)

    def test_filter_preserves_probe_isolation(self) -> None:
        samples = np.zeros((4, 9600))
        samples[:, 639] = 1e-5
        windows = deep.windows(samples)
        self.assertEqual(windows.shape, (15, 4, 640))
        self.assertGreater(np.abs(windows[0]).max(), 0)
        self.assertFalse(np.any(windows[1:]))
        with self.assertRaises(ValueError):
            deep.windows(samples[:, :-1])
        samples[2, 50] = np.nan
        with self.assertRaises(ValueError):
            deep.windows(samples)

    def test_training_scale_and_clip(self) -> None:
        x = np.array([-1, 0, 8, 100])
        y = deep.standardize(x, 2)
        torch.testing.assert_close(y, torch.tensor([-0.5, 0, 4, 6]))
        for invalid in (0.0, -1.0, float("nan")):
            with self.assertRaises(ValueError):
                deep.standardize(x, invalid)

    def test_sampler_uses_every_window_and_both_runs(self) -> None:
        x = torch.arange(960).reshape(32, 2, 15)
        batches = list(deep.batches(x, np.random.default_rng(deep.SEED)))
        self.assertEqual(len(batches), 10)
        for ids, labels in batches:
            self.assertEqual(len(ids), 96)
            self.assertTrue(torch.equal(ids // 30, labels))
            self.assertEqual(len(labels.unique()), 16)
            for label in labels.unique():
                runs = (ids[labels == label] // 15) % 2
                self.assertEqual(torch.bincount(runs).tolist(), [3, 3])
        used = torch.cat([ids for ids, _ in batches])
        self.assertTrue(torch.equal(used.sort().values, x.flatten()))

    def test_contrastive_excludes_self_and_rewards_shared_identity(self) -> None:
        y = torch.arange(16).repeat_interleave(6)
        collapsed = deep.contrastive(torch.ones(96, 16), y)
        self.assertAlmostEqual(collapsed.item(), math.log(95), places=5)
        separated = deep.contrastive(torch.eye(16)[y], y)
        self.assertLess(separated.item(), collapsed.item())
        self.assertAlmostEqual(separated.item(), math.log(5 + 90 * math.exp(-10)), places=5)
        with self.assertRaises(ValueError):
            deep.contrastive(torch.eye(16), torch.arange(16))

    def test_training_and_frozen_inference(self) -> None:
        torch.manual_seed(42)
        model = deep.network().train()
        x = torch.randn(2, 2, 2, 4, 640)
        y = model(x.flatten(0, 2))
        deep.contrastive(y, torch.arange(2).repeat_interleave(4)).backward()
        for param in model.parameters():
            self.assertTrue(torch.isfinite(param.grad).all())
        with self.assertRaises(ValueError):
            deep.embed(model, x)
        model.eval()
        output = deep.embed(model, x)
        self.assertEqual(output.shape, (2, 2, 2, 16))
        np.testing.assert_array_equal(output, deep.embed(model, x))

    def test_report_matches_shared_protocol(self) -> None:
        result = json.loads(deep.OUTPUT.read_text())
        self.assertEqual(len(result["epoch_loss"]), deep.EPOCHS)
        self.assertEqual(result["seed"], deep.SEED)
        self.assertEqual(
            result["parameters"], sum(p.numel() for p in deep.network().parameters())
        )
        self.assertEqual(result["training_subjects"], len(deep.TRAIN))
        self.assertEqual(result["calibration_subjects"], len(deep.CALIBRATION))
        self.assertEqual(result["held_out_subjects"], len(deep.HELD_OUT))
        rows = result["measurements"]
        self.assertEqual(len(rows), 11 * len(deep.DURATIONS))
        for seconds in deep.DURATIONS:
            prefix = f"eegnet_{seconds}s_"
            self.assertEqual(rows[prefix + "genuine_trials"], 16 * (60 // seconds))
            self.assertEqual(rows[prefix + "impostor_trials"], 240 * (60 // seconds))
            for rate in ("eer", "far", "frr"):
                for suffix in ("", "_low", "_high"):
                    self.assertTrue(0 <= rows[prefix + rate + suffix] <= 1)

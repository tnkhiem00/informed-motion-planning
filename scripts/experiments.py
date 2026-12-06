"""Main and ablation runs for the AS13 benchmark"""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

import as14_selected as selected

ROOT = Path(__file__).resolve().parents[1]
OFFICIAL = ROOT / "results/raw"
OMPL = "ompl_rrtconnect"
INFORMED = "informed_rrt_star"
PLANNERS = ("rrt_star", INFORMED, OMPL)
SCENES = {
    2: ("c1_a", "c1_b", "c1_c", "c2_w02", "c2_w06", "c2_w12", "c3_2d_a", "c3_2d_b"),
    3: ("c3_3d_a", "c3_3d_b"),
    4: ("c3_4d_a", "c3_4d_b"),
}
ABLATION = {
    "reference": {},
    "gamma_05": {"gamma_factor": 0.5},
    "gamma_2": {"gamma_factor": 2.0},
    "gamma_4": {"gamma_factor": 4.0},
    "bias_0": {"goal_bias": 0.0},
    "bias_005": {"goal_bias": 0.05},
    "no_rewire": {"rewire": False},
}


@dataclass(frozen=True)
class Run:
    experiment: str
    variant: str
    planner: str
    scene: str
    dim: int
    seed: int

    def record(self, binary, root, scene_hash):
        options = dict(selected.RRT_STAR_OPTIONS)
        if self.planner == OMPL:
            options = {**selected.OMPL_OPTIONS, "log_interval_ms": options["log_interval_ms"]}
        if self.variant:
            options.update(ABLATION[self.variant])
        options.update(clearance_step=0.2, max_time_ms=selected.TIME_MS_BY_DIM[self.dim])
        scene_file = f"scenes/test/{self.scene}.scene"
        stem = Path(self.experiment, self.planner, f"{self.scene}_{self.seed}")
        csv_path = stem.with_suffix(".csv")
        argv = [str(binary), "--planner", self.planner, "--scene", scene_file,
                "--seed", str(self.seed), "--run-id", str(self.seed),
                "--time-ms", str(options["max_time_ms"]), "--eta", str(options["eta"]),
                "--log-interval-ms", str(options["log_interval_ms"]),
                "--clearance-step", str(options["clearance_step"])]
        if self.planner != OMPL:
            argv.extend(["--gamma-factor", str(options["gamma_factor"]),
                         "--goal-bias", str(options["goal_bias"])])
            if not options["rewire"]:
                argv.append("--no-rewire")
        argv.extend(["--out", str(root / csv_path)])
        return dict(experiment=self.experiment, variant=self.variant, planner=self.planner,
                    scene_id=self.scene, dim=self.dim, seed=self.seed, run_id=self.seed,
                    scene_file=scene_file, scene_sha256=scene_hash, options=options,
                    csv=str(csv_path), meta=str(stem.with_suffix(".meta")), argv=argv)


def matrix(binary, root, pilot=False):
    if selected.STATUS != "selected" or selected.OMPL_OPTIONS["eta"] != selected.RRT_STAR_OPTIONS["eta"]:
        raise ValueError("AS14 selection is unavailable or OMPL range differs from RRT* eta")
    runs = []
    seeds = (0,) if pilot else range(50)
    for dim, scenes in SCENES.items():
        for scene in scenes:
            if pilot and scene != "c1_b":
                continue
            data = (ROOT / "scenes/test" / (scene + ".scene")).read_bytes()
            dims = [tokens[1:] for line in data.decode().splitlines()
                    if (tokens := line.partition("#")[0].split()) and tokens[0] == "dim"]
            if dims != [[str(dim)]]:
                raise ValueError(f"Unexpected dimension for {scene}: {dims}")
            digest = sha256(data).hexdigest()
            groups = [("main", "", planner) for planner in PLANNERS]
            if scene == "c1_b":
                groups.extend(("ablation_" + variant, variant, INFORMED) for variant in ABLATION)
            for experiment, variant, planner in groups:
                for seed in seeds:
                    run = Run(experiment, variant, planner, scene, dim, seed)
                    runs.append(run.record(binary, root, digest))
    return runs

"""Write the SQLite schema used by OMPL's benchmark statistics tool."""
from contextlib import closing
import math
import os
import sqlite3
from tempfile import NamedTemporaryFile

SCHEMA = """
CREATE TABLE experiments (
    id INTEGER PRIMARY KEY, name VARCHAR(512), totaltime REAL, timelimit REAL,
    memorylimit REAL, runcount INTEGER, version VARCHAR(128), hostname VARCHAR(1024),
    cpuinfo TEXT, date DATETIME, seed VARCHAR(24), setup TEXT
);
CREATE TABLE plannerConfigs (
    id INTEGER PRIMARY KEY, name VARCHAR(512) NOT NULL, settings TEXT
);
CREATE TABLE enums (
    name VARCHAR(512), value INTEGER, description TEXT, PRIMARY KEY (name, value)
);
CREATE TABLE runs (
    id INTEGER PRIMARY KEY, experimentid INTEGER REFERENCES experiments(id),
    plannerid INTEGER REFERENCES plannerConfigs(id), time REAL, solved BOOLEAN,
    solution_length REAL, first_solution_time REAL, memory REAL,
    graph_states INTEGER, collision_checks INTEGER, iterations INTEGER
);
CREATE TABLE progress (
    runid INTEGER REFERENCES runs(id), time REAL, best_cost REAL, solved BOOLEAN,
    PRIMARY KEY (runid, time)
);
CREATE INDEX run_experiment_planner ON runs(experimentid, plannerid);
CREATE VIEW bestPlannerConfigsPerExperiment AS
    SELECT plannerid, experimentid, AVG(solved) AS avg_solved, AVG(time) AS avg_total_time
    FROM runs GROUP BY plannerid, experimentid;
CREATE VIEW bestPlannerConfigs AS
    SELECT plannerid, AVG(solved) AS avg_solved, AVG(time) AS avg_total_time
    FROM runs GROUP BY plannerid;
"""


def finite(value):
    return float(value) if math.isfinite(value) else None


def populate(db, runs, points):
    experiments = {}
    configs = {}
    for scene, group in runs.groupby("scene_id"):
        cursor = db.execute(
            """INSERT INTO experiments(name, totaltime, timelimit, runcount, version)
               VALUES (?, ?, ?, ?, ?)""",
            (scene, group.elapsed_ms.sum() / 1000, group.budget_ms.iloc[0] / 1000,
             int(group.groupby(["experiment", "planner"]).size().max()), "1.5.2"),
        )
        experiments[scene] = cursor.lastrowid

    progress = points.groupby(["experiment", "scene_id", "planner", "seed", "run_id"])
    for run in runs.itertuples(index=False):
        key = (run.experiment, run.planner)
        if key not in configs:
            name = run.planner if run.experiment == "main" else run.experiment
            configs[key] = db.execute("INSERT INTO plannerConfigs(name) VALUES (?)", (name,)).lastrowid
        cursor = db.execute(
            """INSERT INTO runs(experimentid, plannerid, time, solved, solution_length,
               first_solution_time, memory, graph_states, collision_checks, iterations)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (experiments[run.scene_id], configs[key], run.elapsed_ms / 1000, int(run.solved),
             finite(run.cost), finite(run.first_solution_ms / 1000), run.peak_memory_kb / 1024,
             run.nodes_expanded, run.collision_checks, finite(run.iter)),
        )
        samples = progress.get_group((run.experiment, run.scene_id, run.planner, run.seed, run.run_id))
        db.executemany("INSERT INTO progress VALUES (?, ?, ?, ?)",
                       ((cursor.lastrowid, row.time_ms / 1000, finite(row.cost), int(row.solved))
                        for row in samples.itertuples(index=False)))


def export(destination, runs, points):
    destination.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=destination.parent, delete=False) as stream:
        temporary = stream.name
    try:
        with closing(sqlite3.connect(temporary)) as db, db:
            db.execute("PRAGMA foreign_keys = ON")
            db.executescript(SCHEMA)
            populate(db, runs, points)
        os.replace(temporary, destination)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)

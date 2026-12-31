"""Trains one model per country and writes it as plain JSON.

The estimate is built in layers, on the logarithm of the price:

1. a line for age, engine, fuel, gearbox and 4x4;
2. how far each brand, and each model inside its brand, sits from that line
   (models with few examples are pulled towards their brand);
3. boosted trees that learn what the two layers above leave out.

The trees are exported as lists, so the server needs neither scikit-learn nor
the exact version it was trained with.
"""

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import GroupKFold

FEW_ADVERTS = 20
OLDEST = 30  # from this age on, adverts no longer get cheaper
FEATURES = ["age", "engine", "diesel", "hybrid", "electric", "automatic", "manual", "awd"]


def add_features(rows: pd.DataFrame, age) -> pd.DataFrame:
    return rows.assign(
        age=age, key=rows.brand + "|" + rows.model,
        diesel=rows.fuel.eq("diesel"), hybrid=rows.fuel.eq("hibrido"), electric=rows.fuel.eq("electrico"),
        automatic=rows.gearbox.eq("automatica"), manual=rows.gearbox.eq("manual"))


def _line(rows):
    return np.column_stack([
        np.ones(len(rows)), rows.age, rows.age ** 2, np.log(rows.engine.fillna(2).clip(0.6)),
        rows.diesel, rows.automatic, rows.awd]).astype(float)


def _shrunk(residual, key, strength, robust=False):
    """Effect of each group, pulled towards zero when it has few examples."""
    groups = residual.groupby(key)
    middle = groups.median() if robust else groups.mean()
    return middle * groups.count() / (groups.count() + strength)


class LayeredModel:
    def __init__(self, trees=300, use_versions=False):
        self.trees, self.use_versions = trees, use_versions

    def fit(self, rows, target):
        """Tables are fitted once. Adverts twice: some sellers ask for three times what
        the car is worth, so in the second round the odd ones hardly count."""
        everyone = np.ones(len(rows))
        self._fit(rows, target, everyone)
        if self.use_versions:
            miss = np.abs(target - self.predict(rows)).clip(lower=1e-6)
            self._fit(rows, target, np.minimum(0.2 / miss, 1).values)
        return self

    def _fit(self, rows, target, weights):
        robust = self.use_versions
        line, root = _line(rows), np.sqrt(weights)
        self.line = np.linalg.lstsq(line * root[:, None], target * root, rcond=None)[0]
        rest = target - line @ self.line
        self.brands = _shrunk(rest, rows.brand, 3, robust)
        rest = rest - rows.brand.map(self.brands)
        self.models = _shrunk(rest, rows.key, 1, robust)
        rest = rest - rows.key.map(self.models)
        self.boost = HistGradientBoostingRegressor(
            max_iter=self.trees, learning_rate=0.06, min_samples_leaf=8, l2_regularization=1,
            early_stopping=False, random_state=0).fit(
            self._inputs(rows), rest, sample_weight=weights)
        self.versions = pd.Series(dtype=float)
        if self.use_versions:
            rest = target - self.predict(rows)
            self.versions = _shrunk(rest, rows.key + "|" + rows.version, 4, robust)

    def _inputs(self, rows):
        return np.column_stack([rows[FEATURES].astype(float), rows.brand.map(self.brands).fillna(0),
                                rows.key.map(self.models)])

    def predict(self, rows):
        value = (_line(rows) @ self.line + rows.brand.map(self.brands).fillna(0)
                 + rows.key.map(self.models).fillna(0) + self.boost.predict(self._inputs(rows)))
        if len(self.versions):
            value = value + (rows.key + "|" + rows.version).map(self.versions).fillna(0)
        return value

    def export(self) -> dict:
        trees = []
        for (tree,) in self.boost._predictors:
            nodes = tree.nodes
            trees.append([
                [round(float(n["value"]), 5)] if n["is_leaf"] else
                [int(n["feature_idx"]), float(n["num_threshold"]) if np.isfinite(n["num_threshold"]) else 1e30,
                 int(n["left"]), int(n["right"]), int(n["missing_go_to_left"])]
                for n in nodes])
        # Exact on purpose: rounding these moves a car to another branch of a tree
        effects = lambda s: {k: float(v) for k, v in s.items()}
        return {"line": [float(v) for v in self.line], "brands": effects(self.brands),
                "models": effects(self.models), "versions": effects(self.versions[self.versions.abs() > 0.005]),
                "start": float(np.ravel(self.boost._baseline_prediction)[0]), "trees": trees}


def error_summary(residual) -> dict:
    """Typical miss (median) and the range that holds 8 of every 10 cars."""
    residual = np.asarray(residual)
    return {"typical": round(float(np.expm1(np.median(np.abs(residual)))), 4),
            "low": round(float(np.quantile(residual, 0.1)), 4),
            "high": round(float(np.quantile(residual, 0.9)), 4)}


def errors_by_group(residual, age, adverts) -> list[dict]:
    """An old car, or one with few adverts, is harder: each group gets its own miss."""
    groups, few = [], adverts < FEW_ADVERTS
    for low, high in ((0, 13), (13, 20), (20, 99)):
        for rare in (False, True):
            here = (age >= low) & (age < high) & (few == rare)
            groups.append({"from": low, "few": rare, **error_summary(np.asarray(residual)[here])})
    return groups


def hidden_versions_test(rows, target, folds=4):
    """Prices versions the model never saw, as when someone does not know theirs."""
    groups = rows.key + "|" + rows.version
    miss = np.zeros(len(rows))
    for known, hidden in GroupKFold(folds).split(rows, groups=groups):
        train, test = rows.iloc[known], rows.iloc[hidden]
        guess = LayeredModel().fit(train, target.iloc[known]).predict(test)
        sisters = target.iloc[known].groupby([train.key, train.year]).median()
        middle = np.array([sisters.get(k, np.nan) for k in zip(test.key, test.year)])
        mixed = np.where(np.isnan(middle), guess, (guess + middle) / 2)
        miss[hidden] = target.iloc[hidden] - mixed
    return miss


def hidden_adverts_test(rows, target, folds=5):
    """Prices adverts the model never saw. Repeated adverts stay on one side."""
    same = rows.assign(km=rows.km.fillna(-1)).groupby(["key", "year", "km"]).ngroup()
    miss = np.zeros(len(rows))
    for known, hidden in GroupKFold(folds).split(rows, groups=same):
        model = LayeredModel(use_versions=True).fit(rows.iloc[known], target.iloc[known])
        miss[hidden] = target.iloc[hidden] - model.predict(rows.iloc[hidden])
    return miss


def typical_km(listings) -> list[int]:
    """Usual kilometres at each age, 0 to 30, never going down."""
    middle = listings[listings.age.between(0, 30)].groupby("age").km.median().reindex(range(31)).interpolate()
    return [int(v) for v in middle.rolling(3, center=True, min_periods=1).mean().cummax().round(-3)]


def km_slope(listings, residual, usual) -> float:
    """Change in log price for every 100,000 km over what is usual at that age."""
    extra = extra_km(listings, usual)
    known = extra.notna() & np.isfinite(residual)
    x, y = extra[known], residual[known]
    # Two rounds: the second leaves out wrong adverts
    slope, start = np.polyfit(x, y, 1)
    good = np.abs(y - slope * x - start) < 0.5
    return float(np.polyfit(x[good], y[good], 1)[0])


def extra_km(rows, usual):
    base = rows.age.clip(0, 30).map(lambda a: usual[int(a)])
    return ((rows.km - base) / 1e5).clip(-1.5, 2)


import numpy as np
import pandas as pd

from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler


class FeatureEngineer(BaseEstimator, TransformerMixin):

    def fit(self, X, y=None):
        return self

    def transform(self, X):
        X = X.copy()

        X["last_purchase_date"] = pd.to_datetime(
            X["last_purchase_date"],
            errors="coerce"
        )

        reference_date = pd.Timestamp.today().normalize()

        X["days_since_last_purchase"] = (
            reference_date - X["last_purchase_date"]
        ).dt.days

        X["log_income"] = np.log1p(
            X["monthly_income"].clip(lower=0)
        )

        X["age_income_interaction"] = (
            X["age"] * X["monthly_income"]
        )

        X = X.drop(columns=["last_purchase_date"])

        return X


def build_preprocessor():

    numeric_features = [
        "age",
        "monthly_income",
        "total_purchases",
        "total_quantity",
        "high_priority_tickets",
        "days_since_last_purchase",
        "log_income",
        "age_income_interaction"
    ]

    categorical_features = [
        "gender",
        "location"
    ]

    numeric_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="median")),
        ("scaler", StandardScaler())
    ])

    categorical_pipeline = Pipeline([
        ("imputer", SimpleImputer(strategy="most_frequent")),
        ("encoder", OneHotEncoder(handle_unknown="ignore"))
    ])

    preprocessor = ColumnTransformer([
        ("numeric", numeric_pipeline, numeric_features),
        ("categorical", categorical_pipeline, categorical_features)
    ])

    return Pipeline([
        ("features", FeatureEngineer()),
        ("preprocessor", preprocessor)
    ])

from dataclasses import replace

from backend.aic.service import DEFAULT_ARMS, AicSearchService
from backend.api.aic_routes import set_service

DENSE_CORPUS = "data/aic_corpus_dense1s_reshot"

dense_arms = tuple(
    spec if spec.name == "arm1"
    else replace(spec, corpus_dir=DENSE_CORPUS)
    for spec in DEFAULT_ARMS
)

set_service(AicSearchService(arms=dense_arms))

from backend.aic_app import app

import numpy as np

from green_stock.risk import christoffersen_pvalue, kupiec_pvalue


def test_kupiec_at_and_far_from_target():
    at_target = np.zeros(100, dtype=bool)
    at_target[50] = True
    assert np.isclose(kupiec_pvalue(at_target, 0.01), 1.0)

    too_many = np.zeros(100, dtype=bool)
    too_many[:10] = True
    assert kupiec_pvalue(too_many, 0.01) < 0.001


def test_christoffersen_spread_versus_clustered():
    spread = np.zeros(500, dtype=bool)
    spread[::50] = True
    clustered = np.zeros(500, dtype=bool)
    clustered[200:210] = True
    assert christoffersen_pvalue(spread) > 0.05
    assert christoffersen_pvalue(clustered) < 0.001

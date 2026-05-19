from news_service import score_color, component_color


def test_low_score_is_red():
    assert score_color(0.05) == "red"


def test_boundary_0_1_is_red():
    assert score_color(0.1) == "red"


def test_mid_range_is_orange():
    assert score_color(0.3) == "orange"


def test_boundary_0_5_is_green():
    assert score_color(0.5) == "green"


def test_high_score_is_green():
    assert score_color(0.9) == "green"


def test_impact_maxed_is_orange():
    assert component_color(0.40, 0.4) == "orange"


def test_impact_half_weight_is_orange():
    assert component_color(0.20, 0.4) == "orange"


def test_component_boundary_red():
    assert component_color(0.04, 0.4) == "red"


def test_source_maxed_is_red():
    assert component_color(0.10, 0.1) == "red"


def test_component_zero_is_red():
    assert component_color(0.0, 0.2) == "red"


def test_impact_0_28_is_orange():
    assert component_color(0.28, 0.4) == "orange"


def test_source_0_03_is_red():
    assert component_color(0.03, 0.1) == "red"

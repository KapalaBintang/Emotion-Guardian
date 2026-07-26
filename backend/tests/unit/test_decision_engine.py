import pytest
from app.services.decision import DecisionEngine

def test_decision_engine_level_1_or_2():
    engine = DecisionEngine()
    
    # None should default to safe
    res_none = engine.evaluate(None)
    assert res_none.warning_level == 0
    assert res_none.punishment_type == "none"
    assert res_none.system_action == "proceed_to_llm"
    
    # Level 1
    res_1 = engine.evaluate(1)
    assert res_1.warning_level == 0
    assert res_1.reward_type == "positive_reinforcement"
    
    # Level 2
    res_2 = engine.evaluate(2)
    assert res_2.warning_level == 0
    assert res_2.reward_type == "none"
    assert res_2.system_action == "proceed_to_llm"

def test_decision_engine_level_3():
    engine = DecisionEngine()
    res = engine.evaluate(3)
    assert res.warning_level == 1
    assert res.punishment_type == "none"
    assert res.system_action == "proceed_to_llm"

def test_decision_engine_level_4():
    engine = DecisionEngine()
    res = engine.evaluate(4)
    assert res.warning_level == 2
    assert res.punishment_type == "warning_message"
    assert res.system_action == "proceed_to_llm"

def test_decision_engine_level_5():
    engine = DecisionEngine()
    res = engine.evaluate(5)
    assert res.warning_level == 3
    assert res.punishment_type == "refusal"
    assert res.system_action == "block_llm"
    assert res.system_message is not None

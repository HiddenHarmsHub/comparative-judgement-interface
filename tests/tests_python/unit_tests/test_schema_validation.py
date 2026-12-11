import pytest
from marshmallow import ValidationError

from comparison_interface.configuration.schema import BehaviourConfiguration, Group, StudyConfiguration, Weight


def test_empty_weight_schema_raises_error():
    """
    GIVEN an empty JSON object
    WHEN that object is validated with the weight schema
    THEN a Validation Error is raised
    """
    test_schema = {}
    with pytest.raises(ValidationError) as err:
        weight_schema = Weight()
        weight_schema.load(test_schema)
    assert len(err.value.messages_dict.keys()) == 3


def test_behaviour_configuration_for_escape_route_false():
    """
    GIVEN a behaviour chunk of a JSON schema which has the escape root set to False
    WHEN the behaviour chunk is validated using the BehaviourConfiguration
    THEN no error is raised
    """
    test_behaviour_schema = {
        "supportedLanguages": {"en": "English"},
        "exportPathLocation": "exports",
        "renderUserInstructionPage": False,
        "renderEthicsAgreementPage": False,
        "renderSitePoliciesPage": False,
        "renderCookieBanner": False,
    }
    behaviour_schema = BehaviourConfiguration()
    try:
        behaviour_schema.load(test_behaviour_schema)
    except ValidationError as err:
        assert False, f'ValidationError raised: {err}'


def test_weighted_total_not_allowed_with_multiple_questions():
    """
    GIVEN a study chunk of a JSON schema which has multiple subquestions and selects the weighted-total option
    WHEN the study chunk is validated
    THEN an error is raised
    """
    test_study_schema = {
        "allowTies": True,
        "allowSkip": True,
        "allowBack": True,
        "textMode": False,
        "offerEscapeRouteBetweenCycles": False,
        "rankItemInstructionLabel": "Main question",
        "rankItemSubQuestions": ["subquestion1", "subquestion2"],
        "comparisonConfiguration": {
            "weightConfiguration": 'weighted-total',
            "groups": [
                {
                    "name": "group1",
                    "displayName": "Group 1",
                    "items": [
                        {"name": "north_east", "displayName": "North East", "imageName": "item_1.png"},
                        {"name": "north_west", "displayName": "North West", "imageName": "item_2.png"},
                    ],
                }
            ],
        },
    }
    study_schema = StudyConfiguration()
    with pytest.raises(ValidationError) as exc_info:
        study_schema.load(test_study_schema)
    assert "The weighted-total configuration is not compatible with the multiple sub-questions option" in str(
        exc_info.value
    )


def test_behaviour_configuration_for_escape_route_true_with_all_requirements():
    """
    GIVEN a study chunk of a JSON schema which is has the escape root set to True and all other required keys
    WHEN the study chunk is validated using the StudyConfiguration
    THEN no error is raised
    """
    test_study_schema = {
        "allowTies": True,
        "allowSkip": True,
        "allowBack": True,
        "textMode": False,
        "offerEscapeRouteBetweenCycles": True,
        "cycleLength": 30,
        "maximumCyclesPerUser": 3,
        "rankItemInstructionLabel": "Main question",
        "comparisonConfiguration": {
            "weightConfiguration": 'weighted-total',
            "groups": [
                {
                    "name": "group1",
                    "displayName": "Group 1",
                    "items": [
                        {"name": "north_east", "displayName": "North East", "imageName": "item_1.png"},
                        {"name": "north_west", "displayName": "North West", "imageName": "item_2.png"},
                    ],
                }
            ],
        },
    }
    study_schema = StudyConfiguration()
    result = study_schema.load(test_study_schema)
    assert result['offerEscapeRouteBetweenCycles'] is True
    assert result['cycleLength'] == 30
    assert result['maximumCyclesPerUser'] == 3


def test_behaviour_configuration_for_escape_route_true_with_missing_requirements():
    """
    GIVEN a behaviour chunk of a JSON schema which is has the escape root set to True and is missing the required keys
    WHEN the behaviour chunk is validated using the BehaviourConfiguration
    THEN a Validation Error is raised
    """
    test_study_schema = {
        "allowTies": True,
        "allowSkip": True,
        "allowBack": True,
        "textMode": False,
        "offerEscapeRouteBetweenCycles": True,
        "rankItemInstructionLabel": "Main question",
        "comparisonConfiguration": {
            "weightConfiguration": 'weighted-total',
            "groups": [
                {
                    "name": "group1",
                    "displayName": "Group 1",
                    "items": [
                        {"name": "north_east", "displayName": "North East", "imageName": "item_1.png"},
                        {"name": "north_west", "displayName": "North West", "imageName": "item_2.png"},
                    ],
                }
            ],
        },
    }
    study_schema = StudyConfiguration()
    with pytest.raises(ValidationError) as exc_info:
        study_schema.load(test_study_schema)
    assert (
        "The fields cycleLength and maximumCyclesPerUser are both required if offerEscapeRouteBetweenCycles is true"
        in str(exc_info.value)
    )


def test_group_configuration_with_inconsistent_item_ids():
    """
    GIVEN an group chunk of a JSON schema with some items containing ids
    WHEN the group chunk is validated using the Group schema class
    THEN a Validation Error is raised
    """
    test_group_schema = {
        "name": "group1",
        "displayName": "Group 1",
        "items": [
            {"name": "north_east", "displayName": "North East", "imageName": "item_1.png"},
            {"id": 1, "name": "north_west", "displayName": "North West", "imageName": "item_2.png"},
        ],
    }
    with pytest.raises(ValidationError):
        group_schema = Group()
        group_schema.load(test_group_schema)

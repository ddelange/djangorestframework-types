# mypy ignores a __new__ that does not return an instance of the class,
# so it keeps typing a many=True call as the serializer itself.
# mypy: disable-error-code="assert-type"
from rest_framework.serializers import ListSerializer, Serializer
from rest_framework.utils.serializer_helpers import ReturnList
from typing_extensions import assert_type


def test_serializer_many_builds_a_list_serializer() -> None:
    """many=True makes __new__ return a ListSerializer, whose data is a ReturnList."""

    class ItemSerializer(Serializer):
        pass

    assert_type(ItemSerializer([], many=True), ListSerializer)
    assert_type(ItemSerializer([], many=True).data, ReturnList)
    assert_type(ItemSerializer({}), ItemSerializer)
    assert_type(ItemSerializer({}, many=False), ItemSerializer)

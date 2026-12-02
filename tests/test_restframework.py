from typing import Any, Sequence

from django.db.models import Model
from rest_framework.decorators import permission_classes
from rest_framework.fields import CharField, ChoiceField, DecimalField, DurationField, Field, FileField, JSONField
from rest_framework.filters import FilterBackendProtocol
from rest_framework.generics import (
    CreateAPIView,
    GenericAPIView,
    ListAPIView,
    RetrieveUpdateDestroyAPIView,
)
from rest_framework.permissions import IsAdminUser, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.serializers import ModelSerializer, Serializer
from rest_framework.test import APIClient, APIRequestFactory, APITestCase
from rest_framework.views import APIView
from typing_extensions import assert_type


def test_test_client_types() -> None:
    client = APIClient()

    res = client.get("/api/v1/foo")

    assert_type(res.status_code, int)


def test_decorator_types() -> None:
    permission_classes([IsAuthenticated])
    permission_classes([IsAuthenticated | IsAdminUser])


def test_filter_backends_types() -> None:
    """
    django-filter does not use typing, so we're testing if untyped code also works fine
    with our types.

    https://github.com/carltongibson/django-filter/pull/1585
    """

    class DjangoFilterBackend:
        def filter_queryset(self, request, queryset, view):  # type: ignore
            filterset = self.get_filterset(request, queryset, view)  # type: ignore
            return filterset.qs

    class BookAPIView(GenericAPIView):
        filter_backends = (DjangoFilterBackend,)

    # mypy and pyright works differently here:
    # mypy: Expression is of type "tuple[type[DjangoFilterBackend]]", not "Sequence[type[FilterBackendProtocol]]"  [assert-type]
    # Disable this check for now in mypy.
    # At least assigning to filter_backends works fine, that's our main concern here.
    assert_type(BookAPIView.filter_backends, Sequence[type[FilterBackendProtocol]])  # type: ignore[assert-type]


def test_field_constructor_types() -> None:
    # Field.__new__ returns an instance of the class it is called on, and __deepcopy__ rebuilds that class.
    assert_type(ChoiceField(choices=[("a", "A")]), ChoiceField)
    assert_type(CharField(max_length=3).__deepcopy__({}), CharField)
    # With the class known, each field's __init__ is checked, so it takes what DRF takes.
    assert_type(ChoiceField(choices=[("a", "A")], allow_null=True, default=None), ChoiceField)
    assert_type(FileField(allow_null=True, default=None), FileField)
    assert_type(DecimalField(max_digits=5, decimal_places=2, normalize_output=True), DecimalField)
    assert_type(DurationField(format="iso-8601"), DurationField)


def test_model_serializer_meta_types() -> None:
    # ModelSerializer declares no Meta at runtime, so a serializer's own Meta overrides nothing.
    class BookModel(Model):
        pass

    class BookSerializer(ModelSerializer):
        class Meta:
            model = BookModel
            fields = ("id",)

    book_model: type[BookModel] = BookSerializer.Meta.model
    assert book_model is BookModel


def test_test_case_client_class_types() -> None:
    # Django's test case instantiates client_class for each test, so it holds the client class.
    class SessionAPIClient(APIClient):
        pass

    class SessionTestCase(APITestCase):
        client_class = SessionAPIClient

    client: APIClient = SessionTestCase.client_class()
    assert isinstance(client, APIClient)


def test_serializer_get_fields_override_can_name_a_bare_field() -> None:
    """
    The fields of a serializer are not one field type,
    so an override that annotates them names Field without arguments.
    """

    class FieldsSerializer(Serializer):
        def get_fields(self) -> dict[str, Field]:
            fields = super().get_fields()
            fields["extra"] = CharField()
            return fields

    assert_type(FieldsSerializer().get_fields(), dict[str, Field[Any, Any, Any, Any]])


class AuditedCreateView(CreateAPIView):
    """A generic view's verbs return what the mixin's action returns: a DRF Response, which an override may return."""

    def post(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().post(request, *args, **kwargs)


class AuditedListView(ListAPIView):
    def get(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().get(request, *args, **kwargs)


class AuditedDetailView(RetrieveUpdateDestroyAPIView):
    def put(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().put(request, *args, **kwargs)

    def delete(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        return super().delete(request, *args, **kwargs)


class DeniedView(APIView):
    """DRF's permission_denied takes the code of the PermissionDenied it raises."""

    def check_permissions(self, request: Request) -> None:
        self.permission_denied(request, message="Not today.", code="not_today")

    def check_object_permissions(self, request: Request, obj: object) -> None:
        super().permission_denied(request, code="not_today")


class HidingJSONField(JSONField):
    """JSONField.to_representation hands back the stored JSON value (bytes with binary=True), not a str."""

    def to_representation(self, value: dict[str, object] | list[dict[str, object]]) -> object:
        if self.binary:
            return super().to_representation(value)
        return {"hidden": True}


def test_json_field_to_representation_type() -> None:
    assert_type(JSONField().to_representation({"a": 1}), Any)


def test_test_client_takes_headers_and_query_params() -> None:
    """DRF's test client forwards headers and query_params to Django's, which has taken both since 4.2 and 5.1."""
    client = APIClient()
    headers = {"Referer": "https://example.com"}
    query_params = {"tag": ["a", "b"], "page": "2"}

    client.get("/api/v1/foo", headers=headers, query_params=query_params)
    client.post("/api/v1/foo", {"a": 1}, format="json", headers=headers, query_params=query_params)
    client.put("/api/v1/foo", {"a": 1}, format="json", headers=headers, query_params=query_params)
    client.patch("/api/v1/foo", {"a": 1}, format="json", headers=headers, query_params=query_params)
    client.delete("/api/v1/foo", headers=headers, query_params=query_params)
    client.options("/api/v1/foo", headers=headers, query_params=query_params)

    factory = APIRequestFactory()
    factory.get("/api/v1/foo", headers=headers, query_params=query_params)
    factory.post("/api/v1/foo", {"a": 1}, format="json", headers=headers, query_params=query_params)
    factory.generic("GET", "/api/v1/foo", headers=headers, query_params=query_params)

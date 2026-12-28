from drf_spectacular.generators import SchemaGenerator


def get_schema():
    return SchemaGenerator().get_schema(request=None, public=True)


def test_gateway_and_management_routes_document_different_credentials():
    paths = get_schema()["paths"]

    assert paths["/api/v1/gateway/{api_slug}"]["get"]["security"] == [{"ApiKeyAuth": []}]
    assert paths["/api/v1/applications"]["get"]["security"] == [{"jwtAuth": []}]
    assert set(paths["/api/v1/gateway/{api_slug}"]) == {"get"}


def test_schema_never_documents_the_key_hash():
    assert "key_hash" not in str(get_schema())


def test_docs_page_and_schema_are_served(api_client):
    assert api_client.get("/api/v1/docs").status_code == 200
    assert api_client.get("/api/v1/schema").status_code == 200

import json
import subprocess
import unittest
from pathlib import Path

from main import (
    OPENAPI_METHODS,
    SERVICE_PREFIXES,
    app,
    merge_openapi_documents,
    swagger,
)


ROOT = Path(__file__).resolve().parents[2]
SERVICE_OPERATIONS = {
    "auth": {
        ("POST", "/auth/login"),
        ("POST", "/users"),
        ("PATCH", "/users/{user_id}/deactivate"),
    },
    "catalog": {
        ("GET", "/categories"),
        ("POST", "/categories"),
        ("PUT", "/categories/{category_id}"),
        ("GET", "/uoms"),
        ("POST", "/uoms"),
        ("PUT", "/uoms/{uom_id}"),
        ("GET", "/products"),
        ("POST", "/products"),
        ("PUT", "/products/{product_id}"),
        ("DELETE", "/products/{product_id}"),
        ("POST", "/suppliers"),
        ("POST", "/warehouses"),
        ("POST", "/warehouses/{warehouse_id}/bins"),
    },
    "warehouse": {
        ("POST", "/purchase-orders"),
        ("GET", "/purchase-orders"),
        ("PATCH", "/purchase-orders/{order_id}/close"),
        ("PATCH", "/purchase-orders/{order_id}/cancel"),
        ("POST", "/grns"),
        ("POST", "/stock/issue"),
        ("POST", "/stock/transfer"),
        ("POST", "/stock/adjust"),
        ("PUT", "/stock/expiry/{product_id}"),
        ("GET", "/stock/balance"),
        ("GET", "/stock/ledger"),
    },
    "reports": {
        ("GET", "/alerts/reorder"),
        ("GET", "/alerts/expiry"),
        ("GET", "/reports/valuation"),
        ("GET", "/reports/movement-analysis"),
    },
}
REMOVED_OPERATIONS = {
    "auth": {
        ("GET", "/auth/me"),
        ("GET", "/users"),
    },
    "catalog": {
        ("GET", "/products/{product_id}"),
        ("GET", "/suppliers"),
        ("PUT", "/suppliers/{supplier_id}"),
        ("GET", "/warehouses"),
        ("PUT", "/warehouses/{warehouse_id}"),
        ("GET", "/warehouses/{warehouse_id}/bins"),
        ("PUT", "/warehouses/{warehouse_id}/bins/{bin_id}"),
    },
    "warehouse": {
        ("GET", "/purchase-orders/{order_id}"),
    },
    "reports": set(),
}
REQUIRED_INTERNAL_OPERATIONS = {
    "auth": {("POST", "/internal/introspect")},
    "catalog": {
        ("GET", "/internal/products"),
        ("GET", "/internal/suppliers/{supplier_id}"),
        ("GET", "/internal/warehouses"),
        ("GET", "/internal/warehouses/{warehouse_id}"),
        ("GET", "/internal/bins/{bin_id}"),
        ("GET", "/internal/bins"),
    },
    "warehouse": {
        ("GET", "/stock/internal/balances"),
        ("GET", "/stock/internal/issue-totals"),
    },
}


def spec_operations(spec: dict) -> set[tuple[str, str]]:
    return {
        (method.upper(), path)
        for path, path_item in spec["paths"].items()
        for method in OPENAPI_METHODS
        if method in path_item
    }


def runtime_routes(payload: dict) -> set[tuple[str, str]]:
    return {
        (method.upper(), route["path"])
        for route in payload["routes"]
        for method in route["methods"]
    }


def load_service_app(service: str) -> dict:
    service_dir = ROOT / f"{service}-service"
    python = service_dir / ".venv" / "Scripts" / "python.exe"
    if not python.is_file():
        raise AssertionError(f"Set up the {service}-service virtual environment before testing.")
    code = (
        "import json; "
        "from fastapi.routing import APIRoute; "
        "from app.main import app; "
        "print(json.dumps({"
        "'openapi': app.openapi(), "
        "'routes': ["
        "{'path': route.path, 'methods': sorted(route.methods or []), "
        "'include_in_schema': route.include_in_schema} "
        "for route in app.routes if isinstance(route, APIRoute)"
        "]"
        "}))"
    )
    result = subprocess.run(
        [str(python), "-c", code],
        cwd=service_dir,
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


def service_document(path: str, method: str, operation_id: str) -> dict:
    return {
        "openapi": "3.1.0",
        "info": {"title": "Service", "version": "1.0.0"},
        "paths": {
            path: {
                method: {
                    "operationId": operation_id,
                    "tags": ["Shared"],
                    "requestBody": {
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/Shared"}
                            }
                        }
                    },
                }
            }
        },
        "components": {
            "schemas": {"Shared": {"type": "object"}},
            "securitySchemes": {
                "BearerAuth": {"type": "http", "scheme": "bearer"}
            },
        },
        "security": [{"BearerAuth": []}],
        "tags": [{"name": "Shared"}],
    }


class MergeOpenAPIDocumentsTests(unittest.TestCase):
    def test_prefixes_paths_and_namespaces_components_and_operations(self):
        merged = merge_openapi_documents(
            {"openapi": "3.1.0", "info": {}, "paths": {"/health": {}}},
            {
                "auth": service_document("/auth/login", "post", "login"),
                "catalog": service_document("/products", "get", "list_products"),
            },
        )

        self.assertIn("/health", merged["paths"])
        self.assertIn("/api/auth/auth/login", merged["paths"])
        self.assertIn("/api/catalog/products", merged["paths"])
        self.assertIn("auth__Shared", merged["components"]["schemas"])
        self.assertIn("catalog__Shared", merged["components"]["schemas"])

        auth_operation = merged["paths"]["/api/auth/auth/login"]["post"]
        self.assertEqual(auth_operation["operationId"], "auth_login")
        self.assertEqual(auth_operation["tags"], ["Auth - Shared"])
        self.assertEqual(
            auth_operation["requestBody"]["content"]["application/json"]["schema"]["$ref"],
            "#/components/schemas/auth__Shared",
        )
        self.assertEqual(auth_operation["security"], [{"BearerAuth": []}])

        catalog_operation = merged["paths"]["/api/catalog/products"]["get"]
        self.assertEqual(catalog_operation["operationId"], "catalog_list_products")
        self.assertEqual(catalog_operation["security"], [{"BearerAuth": []}])
        self.assertEqual(
            list(merged["components"]["securitySchemes"]),
            ["BearerAuth"],
        )
        self.assertEqual(merged["servers"], [{"url": "/"}])

    def test_password_oauth_schemes_become_one_pasteable_bearer_scheme(self):
        auth = service_document("/auth/login", "post", "login")
        protected_services = {
            "catalog": service_document("/products", "get", "list_products"),
            "warehouse": service_document("/stock/balance", "get", "stock_balance"),
            "reports": service_document("/reports/valuation", "get", "valuation"),
        }
        documents = {"auth": auth, **protected_services}
        for document in documents.values():
            document["components"]["securitySchemes"] = {
                "OAuth2PasswordBearer": {
                    "type": "oauth2",
                    "flows": {
                        "password": {
                            "tokenUrl": "/api/auth/auth/login",
                            "scopes": {},
                        }
                    },
                }
            }
        auth["paths"]["/auth/login"]["post"]["security"] = []
        for document in protected_services.values():
            path_item = next(iter(document["paths"].values()))
            operation = next(iter(path_item.values()))
            operation["security"] = [{"OAuth2PasswordBearer": []}]

        merged = merge_openapi_documents(
            {"openapi": "3.1.0", "info": {}, "paths": {}},
            documents,
        )

        self.assertEqual(
            merged["components"]["securitySchemes"],
            {
                "BearerAuth": {
                    "type": "http",
                    "scheme": "bearer",
                    "bearerFormat": "JWT",
                    "description": (
                        "Paste the access token returned by "
                        "POST /api/auth/auth/login."
                    ),
                }
            },
        )
        for service, document in protected_services.items():
            path, path_item = next(iter(document["paths"].items()))
            method = next(iter(path_item))
            self.assertEqual(
                merged["paths"][f"/api/{service}{path}"][method]["security"],
                [{"BearerAuth": []}],
            )
        self.assertEqual(
            merged["paths"]["/api/auth/auth/login"]["post"]["security"],
            [],
        )

    def test_different_security_schemes_remain_separate(self):
        catalog = service_document("/products", "get", "list_products")
        catalog["components"]["securitySchemes"]["BearerAuth"] = {
            "type": "apiKey",
            "in": "header",
            "name": "X-Token",
        }

        merged = merge_openapi_documents(
            {"openapi": "3.1.0", "info": {}, "paths": {}},
            {
                "auth": service_document("/auth/login", "post", "login"),
                "catalog": catalog,
            },
        )

        self.assertIn("BearerAuth", merged["components"]["securitySchemes"])
        self.assertIn("catalog__BearerAuth", merged["components"]["securitySchemes"])
        self.assertEqual(
            merged["paths"]["/api/catalog/products"]["get"]["security"],
            [{"catalog__BearerAuth": []}],
        )

    def test_scoped_oauth2_schemes_are_not_converted_to_bearer_auth(self):
        catalog = service_document("/products", "get", "list_products")
        catalog["components"]["securitySchemes"]["OAuth2PasswordBearer"] = {
            "type": "oauth2",
            "flows": {
                "password": {
                    "tokenUrl": "/another-login",
                    "scopes": {"catalog:write": "Write catalog data"},
                }
            },
        }
        catalog["paths"]["/products"]["get"]["security"] = [
            {"OAuth2PasswordBearer": ["catalog:write"]}
        ]

        merged = merge_openapi_documents(
            {"openapi": "3.1.0", "info": {}, "paths": {}},
            {
                "auth": service_document("/auth/login", "post", "login"),
                "catalog": catalog,
            },
        )

        scheme = merged["components"]["securitySchemes"]["OAuth2PasswordBearer"]
        self.assertEqual(scheme["type"], "oauth2")
        self.assertEqual(
            merged["paths"]["/api/catalog/products"]["get"]["security"],
            [{"OAuth2PasswordBearer": ["catalog:write"]}],
        )


class PublicApiSurfaceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.services = {
            service: load_service_app(service)
            for service in SERVICE_OPERATIONS
        }

    def test_gateway_exposes_exactly_32_operations_once(self):
        merged = merge_openapi_documents(
            app.openapi(),
            {
                service: payload["openapi"]
                for service, payload in self.services.items()
            },
        )
        expected = {("GET", "/health")}
        for route_prefix, service in SERVICE_PREFIXES.items():
            expected.update(
                (method, f"/{route_prefix}{path}")
                for method, path in SERVICE_OPERATIONS[service]
            )

        self.assertEqual(len(expected), 32)
        self.assertEqual(spec_operations(merged), expected)
        for path, path_item in merged["paths"].items():
            for method in OPENAPI_METHODS:
                operation = path_item.get(method)
                if operation is not None:
                    self.assertEqual(len(operation.get("tags", [])), 1, (method, path))

    def test_service_specs_and_runtime_routes_match_the_contract(self):
        for service, payload in self.services.items():
            with self.subTest(service=service):
                self.assertEqual(
                    spec_operations(payload["openapi"]),
                    SERVICE_OPERATIONS[service],
                )
                routes = runtime_routes(payload)
                self.assertTrue(
                    REMOVED_OPERATIONS[service].isdisjoint(routes),
                    f"{service} still registers an out-of-scope route",
                )
                health_routes = {
                    (method.upper(), route["path"]): route["include_in_schema"]
                    for route in payload["routes"]
                    for method in route["methods"]
                    if route["path"] == "/health"
                }
                self.assertEqual(health_routes, {("GET", "/health"): False})

                for operation in REQUIRED_INTERNAL_OPERATIONS.get(service, set()):
                    self.assertIn(operation, routes)
                    self.assertNotIn(operation, spec_operations(payload["openapi"]))


class GatewayDocsTests(unittest.TestCase):
    def test_swagger_page_points_to_combined_spec(self):
        page = swagger()

        self.assertIn("/openapi.json", page.body.decode())
        self.assertNotIn("service-selector", page.body.decode())


if __name__ == "__main__":
    unittest.main()

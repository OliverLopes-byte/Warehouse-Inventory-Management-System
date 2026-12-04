import importlib.util
import sys
import unittest

from service_loader import ROOT, isolated_service


class GatewayOpenAPITests(unittest.TestCase):
    def test_merge_prefixes_paths_and_namespaces_operation(self):
        with isolated_service("api-gateway"):
            module_name = "_test_api_gateway_main"
            spec = importlib.util.spec_from_file_location(
                module_name,
                ROOT / "api-gateway" / "main.py",
            )
            if spec is None or spec.loader is None:
                raise RuntimeError("Could not load API Gateway module")
            gateway = importlib.util.module_from_spec(spec)
            sys.modules[module_name] = gateway
            try:
                spec.loader.exec_module(gateway)
                merged = gateway.merge_openapi_documents(
                    {
                        "openapi": "3.1.0",
                        "info": {"title": "Gateway", "version": "1.0.0"},
                        "paths": {"/health": {}},
                    },
                    {
                        "catalog": {
                            "openapi": "3.1.0",
                            "info": {"title": "Catalog", "version": "1.0.0"},
                            "paths": {
                                "/products": {
                                    "get": {
                                        "operationId": "list_products",
                                        "tags": ["Products"],
                                    }
                                }
                            },
                        }
                    },
                )
            finally:
                sys.modules.pop(module_name, None)

        self.assertIn("/health", merged["paths"])
        operation = merged["paths"]["/api/catalog/products"]["get"]
        self.assertEqual(operation["operationId"], "catalog_list_products")
        self.assertEqual(operation["tags"], ["Catalog - Products"])


if __name__ == "__main__":
    unittest.main()

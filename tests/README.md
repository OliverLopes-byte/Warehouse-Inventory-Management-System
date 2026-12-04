# Running tests and coverage

From the repository root, install the test dependencies and run the combined
service function tests:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.\.venv\Scripts\python.exe tests\run_tests.py
```

The runner reports:

- **Functional requirement checks**: passing test cases divided by all test
  cases run. Each case checks a specific behavior; this is not a claim that
  every requirement in the project has a test.
- **Line coverage**: executable Python lines run in the services' `app`
  packages and `api-gateway/main.py`.
- **Final coverage**: the unweighted average of those two percentages.

The existing API Gateway OpenAPI tests remain separate and can be run from
`api-gateway` with:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

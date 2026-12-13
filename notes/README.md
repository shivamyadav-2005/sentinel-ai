# SentinelAI Engineering Handbook

## 1. Project Overview

SentinelAI is a planned AI-powered personal assistant with a specialized cloud security agent.

Its long-term capabilities include general conversation, document retrieval, AWS security auditing, threat analysis, incident investigation, and controlled remediation.

## 2. Development Environment

- Operating system: Windows 11
- Code editor: Visual Studio Code
- Version control: Git
- Programming language: Python 3.12.10
- Package manager: pip 25.0.1
- Repository strategy: Monorepo

## 3. Technology Stack

| Technology | Purpose | Status |
|---|---|---|
| Python | Backend and security tooling | Installed |
| FastAPI | Backend API | Planned |
| React | Web frontend | Planned |
| PostgreSQL | Application database | Planned |
| pgvector | Vector search for RAG | Planned |
| Boto3 | AWS integration | Planned |
| Terraform | Infrastructure as Code | Planned |
| Docker | Application containerization | Planned |
| GitHub Actions | CI/CD | Planned |

## 4. Git and GitHub

Git is a distributed version-control system. It records changes in commits and supports branches and collaboration.

GitHub hosts Git repositories remotely and provides collaboration, issue tracking, and pull requests.

## 5. Windows PATH Troubleshooting

### Problem

The `python` command initially opened the Microsoft Store alias or was not recognized.

### Diagnosis

The actual interpreter existed at:

`%LocalAppData%\\Programs\\Python\\Python312\\python.exe`

Running it directly confirmed Python 3.12.10 and pip 25.0.1 were installed.

### Resolution

Python's installation directory and Scripts directory were added to the user PATH. VS Code was restarted so new terminals could inherit the updated environment.

### Lesson

Successful installation, executable discovery, and environment-variable configuration are separate concerns.

## 6. Project Structure

- `backend/`: API, AI orchestration, and security logic
- `frontend/`: Web interface
- `infrastructure/terraform/`: Infrastructure definitions
- `tests/`: Automated tests
- `docs/`: Architecture and security documentation
- `notes/`: Learning notes and interview preparation

## 7. Security Principles

- Never commit secrets.
- Apply least privilege.
- Validate user input.
- Treat AI output as untrusted.
- Gate sensitive actions behind authorization.
- Log and verify security-sensitive operations.

## 8. Current Milestone

Initial repository structure and configuration files.

## 9. Next Milestone

Initialize Git, connect the GitHub remote, and create the first commit.


## 11. First Working Backend

### Technology
- FastAPI: API framework
- Uvicorn: ASGI web server

### Run the server
python -m uvicorn backend.main:app --reload

### Endpoints
- GET /: Root endpoint
- GET /health: Health check
- GET /docs: Interactive API documentation

### HTTP Status Codes
- 200 OK: Request succeeded.
- 404 Not Found: Requested resource does not exist.

### Current Status
The backend starts successfully.
Both the root endpoint and health endpoint return 200 OK.
The favicon request returns 404 because no favicon has been configured.



## 12. Automated Testing

### Tools
- pytest: Runs automated tests.
- HTTPX: Provides the HTTP client used by FastAPI's TestClient.

### Run tests
python -m pytest -v

### Current tests
- test_root_endpoint: Checks the root response.
- test_health_endpoint: Checks the health response.

### Why automated tests?
- Detect regressions after code changes.
- Verify expected status codes and response data.
- Reduce the need for repetitive manual testing.

### Current milestone
Automated tests added for the root and health endpoints.



## 13. Configuration Management

### Package
- pydantic-settings: Loads and validates application settings.

### Configuration module
- File: backend/config.py
- Settings are defined in a Settings class.
- Environment variables can override default values.
- A local .env file can provide development settings.

### Security
- Never commit real credentials or API keys.
- Keep .env private.
- Use .env.example to document required configuration keys.

### Current milestone
Centralized application configuration has been added.




## 14. Configuration Testing

### Tests implemented
- Verify the default application name.
- Verify environment-variable overrides.
- Use pytest's monkeypatch fixture to isolate environment changes.
- Set `_env_file=None` to prevent `.env` values from affecting these tests.

### Key learning
Environment-variable overrides allow application settings to change
without modifying Python source code.

### Current milestone
Automated tests cover configuration defaults and environment overrides.


## 15. Backend Structure and Error Handling

### Route organization
- `backend/routes/health.py` contains the root and health endpoints.
- `backend/routes/__init__.py` marks the routes directory as a Python package.
- `backend/main.py` creates the FastAPI application and registers the router.

### Error handling
- `backend/errors.py` defines the reusable `APIError` exception.
- `resource_not_found()` creates a standard HTTP 404 error.
- `backend/main.py` registers a custom exception handler for `APIError`.
- Custom API errors return a JSON body containing the error message and status code.

### Testing
- Tests cover the configuration defaults and environment overrides.
- Tests cover the root and health endpoints.
- Tests verify the custom error helper and its HTTP response format.

### Current milestone
Backend routes have been separated from application setup, and custom API error handling has been implemented and tested.


## 16. Request Validation with Pydantic

### Request schema
- File: `backend/schemas.py`
- `ScanRequest` defines the expected scan request fields.
- `region` must contain at least one character.
- `scan_name` must contain between 1 and 100 characters.

### Scan endpoint
- File: `backend/routes/scans.py`
- Method: POST
- Path: `/scans/`
- Validates request data using `ScanRequest`.
- Returns the validated request data.
- Does not execute an AWS scan yet.

### Application integration
- File: `backend/main.py`
- Registers the scans router with the FastAPI application.

### Testing
- File: `tests/test_schemas.py`
- Tests valid schema data and rejects empty fields.
- `tests/test_main.py` tests valid scan requests and rejects an empty region with HTTP 422.

### Current milestone
Request validation is implemented and covered by automated tests.


## 17. Advanced Request Validation

### Objective

Improve the security and reliability of SentinelAI's scan
request API by validating user input before processing it.

### 17.1 Whitespace Validation

We configured the ScanRequest Pydantic model using:

```python
model_config = ConfigDict(str_strip_whitespace=True)
```

This automatically removes leading and trailing whitespace
from string fields before validation.

Examples:

- `"  Security Audit  "` becomes `"Security Audit"`
- `"   "` is rejected by the minimum-length constraint.

### 17.2 AWS Region Format Validation

We added a custom Pydantic field validator:

```python
@field_validator("region")
@classmethod
def validate_region_format(cls, value: str) -> str:
    pattern = r"^[a-z]{2}(?:-gov)?-[a-z]+-\d+$"

    if not re.fullmatch(pattern, value):
        raise ValueError(
            "Region must follow a format such as ap-south-1"
        )

    return value
```

This checks whether the supplied region follows a common
AWS region naming pattern.

Examples:

- `ap-south-1` — accepted
- `eu-west-2` — accepted
- `abc` — rejected
- `ap-south` — rejected

Important: Format validation does not confirm that the
region exists or is enabled in an AWS account.

### 17.3 Automated Testing

We added tests covering:

- Whitespace-only region rejection
- Whitespace-only scan name rejection
- Automatic whitespace trimming
- Invalid region-format rejection
- Valid region-format acceptance

Latest test result:

16 passed, 1 non-blocking deprecation warning.

### 17.4 Engineering Concepts Learned

- Input sanitization
- Pydantic ConfigDict
- Custom field validators
- Regular expressions
- Defensive API design
- Automated validation testing

### Next Steps

- Commit and push validation improvements
- Continue developing the scan API
- Prepare the AWS security scanning service


## 18. S3 Public-Access Configuration Analysis

### Objective

Create the first cloud security analysis service for SentinelAI
without requiring an AWS account during development.

### 18.1 Service Structure

Created the following files:

- `backend/services/__init__.py`
- `backend/services/s3_scanner.py`
- `tests/test_s3_scanner.py`

The service layer separates security analysis from API routes.

### 18.2 Scanner Function

The function `analyze_bucket_public_access()` accepts a bucket
name and public-access-block configuration.

It checks these four S3 settings:

- `BlockPublicAcls`
- `IgnorePublicAcls`
- `BlockPublicPolicy`
- `RestrictPublicBuckets`

If all four settings are enabled, the result is `PASS` with
`INFO` severity.

If one or more settings are disabled, the result is `WARNING`
with `HIGH` severity.

If configuration is unavailable, the result is `WARNING`.
Missing configuration does not prove that a bucket is public.

### 18.3 Testing Strategy

Tests use sample dictionaries rather than real AWS requests.

Scenarios covered:

1. All four protections enabled.
2. A public-access protection disabled.
3. Public-access configuration unavailable.

Latest full test result: 19 passed, 1 non-blocking warning.

### 18.4 Current Limitations

- The scanner does not connect to AWS.
- It does not retrieve real bucket configurations.
- It does not inspect bucket policies or ACLs.
- A disabled protection setting does not by itself prove public exposure.
- No AWS resources are modified.

### 18.5 Next Steps

- Add the S3 scanner's API and AWS integration design.
- Test AWS responses using mocks.
- Inspect bucket policies and ACLs to assess public exposure.
- Return structured findings through the scan API.


## 19. S3 Bucket Policy Analysis

### Objective

Extend the S3 scanner to identify potentially risky bucket
policies using sample policy data, without connecting to AWS.

### 19.1 New Function

Implemented `analyze_bucket_policy()` in
`backend/services/s3_scanner.py`.

The function examines policy statements and identifies
`Allow` statements containing wildcard principals.

Supported examples include:

- `"Principal": "*"`
- `"Principal": {"AWS": "*"}`

It also handles the `AWS` principal represented as a list.

### 19.2 Findings

- A matching wildcard principal produces a `WARNING`
  with `HIGH` severity.
- A missing policy produces a `WARNING` with `MEDIUM`
  severity because exposure cannot be assessed.
- No matching wildcard principal produces `PASS` for this
  specific check.

### 19.3 Automated Tests

Added tests for:

1. Wildcard principal detection.
2. A non-wildcard AWS principal.
3. Missing bucket policy.

Latest full test result: 22 passed, 1 non-blocking warning.

### 19.4 Limitations

This is a basic policy pattern check, not a complete AWS
authorization evaluator.

It does not evaluate all policy conditions, explicit denies,
ACLs, access points, or the effective permissions created
by other AWS controls.

A wildcard principal is a potential risk indicator, not
proof that a bucket is publicly accessible.

### Next Steps

- Review and commit the policy analyzer.
- Integrate the checks with the scan API.
- Later, retrieve real AWS policy data using Boto3.


## 20. Scan API Integration with S3 Analysis

### Objective

Connect the existing S3 security analysis functions to
the FastAPI scan endpoint.

### 20.1 Updated Endpoint

The `POST /scans/` endpoint now:

1. Validates the request using `ScanRequest`.
2. Supplies sample public-access-block configuration.
3. Supplies a sample S3 bucket policy.
4. Runs both S3 analysis functions.
5. Returns the request, findings, and data source.

### 20.2 Response Structure

The response contains:

- `message`: indicates that mock analysis completed.
- `scan`: the validated scan request.
- `findings`: structured results from both checks.
- `source`: `mock_data`, identifying the sample data source.

The sample configuration produces a `PASS` finding for
public-access-block settings and a `WARNING` finding for
a policy containing a wildcard principal.

### 20.3 Testing

Updated the scan endpoint test to verify the new response
structure and both finding statuses.

Latest full test result: 22 passed, 1 non-blocking warning.

### 20.4 Current Limitations

- The endpoint uses hard-coded sample data.
- It does not connect to AWS or inspect real buckets.
- The findings are demonstrations, not real security results.
- Wildcard-principal detection is a basic policy check,
  not a complete AWS authorization evaluation.

### Next Steps

- Commit and push the API integration.
- Separate mock data from production scanning logic.
- Add a proper AWS client layer when AWS access is available.


## 21. Separating Mock Data from API Routes

### Objective

Separate sample S3 data from the scan API route to improve
code organization and prepare for future AWS integration.

### 21.1 New Module

Created `backend/services/s3_mock_data.py` with three functions:

- `get_mock_bucket_name()`
- `get_mock_public_access_block()`
- `get_mock_bucket_policy()`

These functions return fictional bucket information and
sample security configuration data for local development.

### 21.2 Updated Scan Route

Updated `backend/routes/scans.py` to import the mock-data
functions and pass their results to the existing S3 analysis
functions.

The route remains responsible for handling the API request
and returning the structured findings.

### 21.3 Separation of Responsibilities

- `s3_mock_data.py` provides sample data.
- `s3_scanner.py` analyzes the supplied data.
- `scans.py` handles the API request and response.

### 21.4 Testing

The complete test suite passed after the refactoring.

Latest result: 22 passed, 1 non-blocking warning.

### 21.5 Current Limitations

The endpoint still uses mock data. It does not connect to AWS,
retrieve real bucket configurations, or perform a live scan.

### Next Steps

- Commit and push the refactoring.
- Introduce an AWS client layer when AWS access is available.
- Keep mock-based tests so development can continue locally.

## 22. Expanded S3 Scanner Test Coverage

### Objective

Improve confidence in the S3 security analysis logic by testing additional bucket policy scenarios.

### 22.1 Public Access Block Tests

Tested configurations where all four public-access protections are enabled, where a protection is disabled, and where the configuration is missing.

### 22.2 Bucket Policy Tests

Added coverage for:
- A wildcard `Principal` set to `"*"`.
- A wildcard AWS principal represented as a dictionary.
- A wildcard AWS principal included in a list.
- A non-wildcard AWS principal.
- A wildcard principal in an explicit `Deny` statement.
- Multiple policy statements with different principals.
- A missing bucket policy.

### 22.3 Test Results

Latest test result: **26 passed, 0 failed, 1 warning.**

The warning concerns deprecated `httpx` integration in the installed Starlette test client. It does not prevent the test suite from passing.

### 22.4 Security Limitations

These tests validate the behavior of SentinelAI's basic policy-pattern checks. They do not prove whether an S3 bucket is publicly accessible in every possible AWS configuration. Full access evaluation requires considering policy conditions, explicit denies, ACLs, access points, and other applicable controls.

### Next Steps

- Review the scanner's handling of malformed or unexpected policy data.
- Add more edge-case tests.
- Commit and push the verified changes after reviewing Git status.

## 23. S3 Scanner Input Validation and Hardening

### Objective

Improve the scanner's handling of missing, malformed, or unexpected S3 security configuration data.

### 23.1 Public Access Block Validation

The scanner now checks whether the public-access configuration and its settings are dictionaries. Missing or invalid settings return a warning rather than a passing result.

Each of the four public-access protection settings must be explicitly set to `True` for the check to pass.

### 23.2 Bucket Policy Validation

The scanner validates the policy structure before analyzing statements. It handles:
- Missing policy data.
- Missing `Statement` fields.
- Invalid `Statement` types.
- Invalid individual statements.
- Statements with missing or unsupported `Effect` values.

Malformed or incomplete policy data produces a warning instead of being silently treated as safe.

### 23.3 Test Results

Latest test result: **33 passed, 0 failed, 1 warning.**

The remaining warning concerns deprecated `httpx` integration in the installed Starlette test client. It does not prevent the test suite from passing.

### 23.4 Security Limitations

The scanner detects selected wildcard-principal patterns and validates basic input structure. It does not calculate effective AWS permissions or guarantee that a bucket is private.

Further improvements should consider policy conditions, explicit denies, ACLs, access points, and other AWS authorization controls.

### Next Steps

- Review the API response for malformed input scenarios.
- Add dedicated tests for any newly identified edge cases.
- Commit and push the verified changes after checking Git status.

## 24. Scan API Request Validation Tests

### Objective

Expand API test coverage to verify that invalid scan requests are rejected before reaching the scanner.

### 24.1 Valid Request

Verified that a valid scan request returns HTTP 200 and includes the expected scan details, mock-data source, and security findings.

### 24.2 Invalid Request Scenarios

Added tests for:
- Missing `region`.
- Missing `scan_name`.
- Empty region.
- Empty scan name.
- Whitespace-only values.
- Invalid region format.
- JSON arrays instead of JSON objects.
- Malformed JSON request bodies.

These invalid requests are expected to return HTTP 422.

### 24.3 Test Results

Latest test result: **40 passed, 0 failed, 1 warning.**

The warning concerns deprecated `httpx` integration in the installed Starlette test client and does not prevent the tests from passing.

### 24.4 Scope

This milestone improves automated verification of request validation. It does not introduce new application behavior or connect the API to AWS.

### Next Steps

- Review the current API and error-handling implementation.
- Identify any remaining validation or response-handling gaps.
- Commit and push the verified changes after checking Git status.

## 25. Typed Scan API Response Models

### Objective

Introduce Pydantic response models to define and validate the structure of scan API responses.

### 25.1 ScanFinding

Created a `ScanFinding` model with fields for:
- Bucket name.
- Security check identifier.
- Status.
- Severity.
- Message.
- Optional details.

The model allows additional fields to preserve future finding metadata.

### 25.2 ScanResponse

Created a `ScanResponse` model containing:
- The response message.
- The validated scan request.
- A list of structured security findings.
- The data source identifier.

The source is currently restricted to `mock_data`.

### 25.3 Scan Route Integration

Updated `backend/routes/scans.py` to declare `ScanResponse` as its response model and return a validated `ScanResponse` instance.

FastAPI can use this model to validate returned data and document the response schema in OpenAPI.

### 25.4 Test Results

Latest test result: **40 passed, 0 failed, 1 warning.**

The warning concerns deprecated `httpx` integration in the installed Starlette test client.

### 25.5 Current Scope

The endpoint continues to use local mock data. This change defines the API response contract; it does not introduce live AWS integration.

### Next Steps

- Add dedicated tests for the response schema.
- Verify the generated OpenAPI documentation.
- Commit and push the changes after checking Git status.

## 26. Finding Explanations and Remediation Guidance

### 26.1 Overview

Extended the scan findings with rule-based security explanations, potential impact, and recommended remediation steps.

The guidance is generated locally from the scanner finding type and status. No external AI service is used.

### 26.2 API Schema

Updated `backend/schemas.py` so `ScanFinding` includes:
- `explanation`: Plain-language description of the finding.
- `potential_impact`: Possible consequences if the issue applies to a real environment.
- `remediation`: An ordered list of recommended investigation or remediation steps.

The existing finding fields and `ScanResponse` structure are retained. The response source remains restricted to `mock_data`.

### 26.3 Scan Route Integration

Updated `backend/routes/scans.py` to enrich scanner findings with rule-based guidance before returning the response.

The S3 public-access-block check has guidance for passing and warning results. The S3 bucket-policy check explains the wildcard-principal pattern and recommends reviewing the policy's effect, actions, resources, conditions, and applicable access controls.

The scanner performs limited pattern checks. It is not a complete AWS authorization evaluator.

### 26.4 Frontend Integration

Updated `frontend/src/App.jsx` to display an expandable explanation and remediation section for each finding.

The dashboard retains its scan form, summary statistics, findings table, and JSON export. The exported report includes the enriched scan response.

### 26.5 Development and Security Scope

- Findings continue to use local mock data.
- No live AWS resources are scanned or changed.
- Guidance is rule-based and is not generated by an AI model.
- Remediation instructions must be checked against the actual environment before changes are applied.
- CORS configuration allows the local Vite development origins.

### 26.6 Verification

The frontend production build completed successfully using `npm run build`.

The backend test suite was reported as passing after the remediation guidance changes. Record the exact test count from the latest `python -m pytest -q` output when available.

### 26.7 Next Steps

- Review the final diff and verify all tests.
- Commit and push the remediation guidance milestone.
- Add dedicated tests for the new guidance fields.
- Improve the findings table presentation and verify the exported JSON report.


## 27. Automated Tests for Remediation Guidance

### 27.1 Purpose

Added dedicated automated tests for the rule-based security finding explanations, potential impacts, and remediation recommendations.

### 27.2 Test Coverage

The new `tests/test_remediation_guidance.py` covers:
- Required explanation, impact, and remediation fields.
- S3 public-access-block guidance for PASS and WARNING findings.
- S3 bucket-policy guidance for WARNING and PASS findings.
- Fallback guidance for an unknown check.
- Validation of required `ScanFinding` fields.
- Validation that `ScanResponse.source` only accepts `mock_data`.

### 27.3 Verification

Command:
`python -m pytest -q`

Result: **50 passed, 1 warning**.

The warning is a Starlette deprecation notice concerning the use of `httpx` with `starlette.testclient`. It does not cause the test suite to fail.

### 27.4 Security Scope

All scan results remain based on local mock data. These tests do not connect to AWS or verify real cloud resources.

### 27.5 Next Steps

- Review the staged changes.
- Commit and push the automated test milestone.
- Verify that JSON export includes the enriched findings.
- Continue developing the SentinelAI security analyst experience.

## 28. Analyst Mode MVP

### 28.1 Overview

Analyst Mode adds a security analyst chat interface to the SentinelAI dashboard. It allows users to ask questions about findings from their latest security scan.

The initial implementation uses a deterministic, local rule-based analysis engine. It does not use an external AI model or connect to AWS.

### 28.2 Backend Architecture

The Analyst Mode backend consists of three main files:

- `backend/analyst_schemas.py` - Defines chat request and response schemas.
- `backend/routes/analyst.py` - Provides the Analyst API endpoint.
- `backend/services/analyst.py` - Implements the rule-based analysis logic.

The router is registered in `backend/main.py`.

### 28.3 API Endpoint

**POST `/analyst/chat`**

The endpoint accepts:
- A user question.
- Findings supplied from the latest scan.

The response contains:
- `answer` - Generated analysis.
- `priority` - HIGH, MEDIUM, or LOW.
- `source` - `rule_based_analysis`.

### 28.4 Analysis Capabilities

The current rule-based analyst supports:

1. Identifying high-priority security findings.
2. Explaining security risks and potential impacts.
3. Providing remediation recommendations.
4. Summarizing the supplied scan findings.

The analysis uses the findings passed by the frontend. It does not independently retrieve AWS resources or historical scans.

### 28.5 Frontend Integration

The Analyst Mode interface is integrated into `frontend/src/App.jsx`.

Implemented features:

- Analyst Mode navigation link.
- Security analyst chat interface.
- User and assistant message display.
- Suggested questions.
- Loading and error states.
- Priority and analysis-source labels.
- Connection to the latest scan findings through the `/analyst/chat` API.

The chat requires a completed scan before questions can be submitted.

### 28.6 Verification

The following functionality has been manually verified:

- Analyst API successfully processes a chat request.
- HIGH-severity S3 bucket policy findings are identified.
- Remediation questions return relevant recommended steps.
- The React frontend successfully communicates with the backend.
- Analyst responses appear in the dashboard chat interface.
- The frontend production build completes successfully.

### 28.7 Security Scope and Limitations

- Scan findings are based on local mock data.
- Analyst responses are generated using deterministic rules.
- No external AI model is integrated.
- No live AWS resources are accessed.
- The analyst does not retain conversation context on the backend.
- Recommendations must be verified against actual AWS configurations before implementation.

### 28.8 Future Improvements

- Finding-specific analysis and selection.
- Better multi-turn conversation context.
- Risk scoring and prioritization.
- Scan history and comparison.
- Integration with an external AI model.
- Secure AWS integration when credentials and infrastructure are available.


## 29. Risk Scoring and Risk-Based Prioritization

### 29.1 Objective

Introduce a prototype risk-scoring engine that assigns a numerical risk score and risk level to each security finding.

The objective is to help users prioritize findings instead of reviewing them in an arbitrary order.

### 29.2 Risk Scoring Engine

Created `backend/services/risk_scoring.py`.

The scoring engine uses:
- Severity base scores:
  - HIGH: 80
  - MEDIUM: 55
  - LOW: 25
  - INFO: 0
- Status adjustments:
  - WARNING: +10
  - PASS: -20

The final score is restricted to the range 0–100.

Risk classification:
- HIGH: 70–100
- MEDIUM: 40–69
- LOW: 1–39
- INFO: 0

Example:
- HIGH + WARNING = 90 (HIGH)
- MEDIUM + WARNING = 65 (MEDIUM)
- INFO + PASS = 0 (INFO)

These values are prototype heuristics, not validated industry risk ratings or probabilities.

### 29.3 API Integration

Updated:
- `backend/routes/scans.py`
- `backend/schemas.py`

The scan route now:
1. Generates the existing mock-data findings.
2. Calculates a risk score for every finding.
3. Adds `risk_score`, `risk_level`, and `risk_explanation`.
4. Sorts findings by risk score in descending order.
5. Returns the prioritized findings through the existing ScanResponse model.

The ScanFinding schema validates the score range and permitted risk levels.

### 29.4 Frontend Integration

Updated `frontend/src/App.jsx`.

Implemented:
- Four risk summary cards: HIGH, MEDIUM, LOW, and INFO.
- Risk scores and risk levels in the findings table.
- Descending risk-priority presentation.
- Risk explanations in finding details.
- Risk score information in Analyst Mode responses.

### 29.5 Verification

Backend automated tests:

Command:
`python -m pytest`

Result: **90 passed, 1 non-blocking warning.**

Frontend production build:

Command:
`npm run build`

Result: Successful Vite production build.

Manual browser verification confirmed:
- Dashboard risk counts: HIGH 1, MEDIUM 0, LOW 0, INFO 1.
- S3 bucket policy finding: 90/100, HIGH.
- S3 public-access-block finding: 0/100, INFO.
- Findings are sorted by descending risk score.
- Analyst Mode explains the wildcard-principal finding and its potential impact.

### 29.6 Security Scope and Limitations

- All scan findings still use local mock data.
- No live AWS resources are accessed.
- No AWS resources are modified.
- Risk scores are heuristic indicators, not probabilities.
- A wildcard principal alone does not prove that an S3 bucket is publicly accessible.
- Effective AWS access requires consideration of policies, conditions, explicit denies, ACLs, access points, and other applicable controls.

### 29.7 Files Changed

- `backend/services/risk_scoring.py` – Existing scoring engine integrated into the scan workflow.
- `backend/routes/scans.py` – Risk enrichment and prioritization.
- `backend/schemas.py` – Risk fields and validation.
- `frontend/src/App.jsx` – Risk dashboard and findings presentation.
- `tests/test_main.py` – Scan prioritization assertions.
- `tests/test_remediation_guidance.py` – Updated finding schema validation.

### 29.8 Next Steps

- Review the final Git diff.
- Commit and push the verified Day 4 changes.
- Continue with the next SentinelAI development milestone.



## 30. Scan History and Comparison

### 30.1 Objective

Implement persistent scan history and scan-to-scan comparison so users can review previously completed scans and identify changes in security findings and risk scores.

This milestone uses a local SQLite database and mock S3 scan data. It does not require an AWS account or paid infrastructure.

### 30.2 SQLite Persistence

Created `backend/services/scan_history.py`.

Implemented:
- SQLite database initialization.
- Automatic creation of the database directory.
- Saving completed scan snapshots.
- Listing historical scans, newest first.
- Retrieving an individual scan by ID.
- Storing findings as JSON.
- Configurable database location through `SENTINELAI_DB_PATH`.

Default database location:

`data/sentinelai.db`

The local database and generated data are excluded from Git through `.gitignore`.

### 30.3 Scan API Integration

Updated `backend/routes/scans.py`.

After generating and prioritizing findings, the scan endpoint saves the completed scan with:
- Scan name.
- AWS region selected for the scan.
- Data source (`mock_data`).
- Creation timestamp.
- Complete finding snapshot.

The current implementation uses sample data and does not contact AWS.

### 30.4 History API

Created `backend/routes/history.py`.

Implemented endpoints:

- `GET /scans/history/` - List historical scans.
- `GET /scans/history/{scan_id}` - Retrieve one scan.
- `GET /scans/history/compare` - Compare two saved scans.

The comparison endpoint validates that:
- Both scan IDs are different.
- Both records exist.
- Both scans use the same region.
- Both scans use the same data source.

### 30.5 Scan Comparison Service

Created `backend/services/scan_comparison.py`.

Finding identity is matched using:
- Bucket name.
- Security check identifier.

The comparison service identifies:

1. New findings: Present in the newer scan but absent from the older scan.
2. Resolved findings: Present in the older scan but absent from the newer scan.
3. Unchanged findings: Present in both scans.
4. Risk changes: Existing findings whose individual risk scores changed.

It also calculates aggregate risk as the sum of individual finding risk scores.

Important: Aggregate risk is not normalized to a 0-100 scale.

### 30.6 Frontend Integration

Updated `frontend/src/App.jsx` and created `frontend/src/History.css`.

Implemented:
- Scan History navigation.
- Historical scan list.
- Scan names, timestamps, regions, sources, and finding counts.
- Older and newer scan selection.
- Scan comparison controls.
- New, resolved, and unchanged finding sections.
- Individual finding risk changes.
- Aggregate risk comparison and trend.
- Loading, error, and empty states.
- Automatic history loading and refresh after scans.

The existing Security Scanner, Findings, JSON export, risk dashboard, and Analyst Mode are retained.

### 30.7 CORS Configuration

Updated `backend/main.py` to allow the local Vite development origins on ports 5173 and 5174.

This allows the local React frontend to communicate with the FastAPI backend during development.

### 30.8 Automated Testing

Added:
- `tests/test_scan_history.py`
- `tests/test_scan_comparison.py`

Updated `tests/test_main.py` to verify scan persistence.

Tests cover:
- Saving and retrieving scan snapshots.
- Listing scans in newest-first order.
- Missing scan handling.
- History API responses.
- New, resolved, and unchanged finding detection.
- Individual risk score changes.
- Aggregate risk calculations.
- Invalid comparison requests.
- Region validation.

Final backend test result:

**102 passed, 0 failed, 1 non-blocking warning.**

### 30.9 Manual Verification

Verified locally:
- SQLite database initialization.
- Scan persistence across backend restart.
- Retrieval of two saved scan records.
- Successful history API responses.
- Successful scan comparison.
- Frontend history loading.
- Frontend comparison summary.
- Detailed finding comparison sections.
- CORS communication between frontend and backend.

The two demonstration scans produced:
- New findings: 0.
- Resolved findings: 0.
- Unchanged findings: 2.
- Risk changes: 0.
- Older aggregate score: 90.
- Newer aggregate score: 90.
- Aggregate score delta: 0.

These results are expected because both scans use the same mock dataset. They verify the identical-snapshot comparison path, not every possible change scenario.

### 30.10 Final Build Verification

Command:

`npm --prefix frontend run build`

Result: Successful production build.

- 18 modules transformed.
- Build completed in 116 ms.

### 30.11 Current Limitations

- No live AWS scanning.
- SQLite is currently a local development database.
- Finding identity uses bucket name and check identifier.
- Aggregate risk is a simple sum, not a normalized security score.
- Comparison logic still needs a test scenario containing genuinely different snapshots.
- Risk scoring remains prototype heuristic logic.

### 30.12 Next Milestone

- Review the complete Git diff.
- Verify all changed files and ensure no generated database or build files are staged.
- Commit and push the verified Day 5 milestone.
- Continue with the next SentinelAI development milestone.



## 31. Finding Lifecycle Management

### 31.1 Objective

Implement a persistent finding lifecycle workflow so users can track security findings from initial detection through review, investigation, and resolution.

The feature uses the existing local SQLite persistence layer and mock S3 scan data. It does not require an AWS account or paid infrastructure.

### 31.2 Finding Lifecycle States

Implemented four lifecycle states:

- OPEN
- ACKNOWLEDGED
- IN_PROGRESS
- RESOLVED

Allowed transitions:

- OPEN -> ACKNOWLEDGED
- ACKNOWLEDGED -> OPEN
- ACKNOWLEDGED -> IN_PROGRESS
- IN_PROGRESS -> OPEN
- IN_PROGRESS -> ACKNOWLEDGED
- IN_PROGRESS -> RESOLVED

RESOLVED is a terminal state and cannot be reopened through the current transition workflow.

### 31.3 Backend Architecture

Implemented:

- `backend/services/finding_lifecycle.py`
- `backend/routes/findings.py`
- `tests/test_finding_lifecycle.py`
- `tests/test_finding_routes.py`

The lifecycle service registers eligible scan findings, manages status transitions, and records audit events.

WARNING findings are automatically registered. PASS findings are ignored.

When a previously resolved finding is detected again in a subsequent scan, it can be reopened by the registration workflow.

The existing scan response schema remains unchanged.

### 31.4 API Endpoints

Registered the Finding Lifecycle router in `backend/main.py`.

Implemented:

- `GET /findings/` - List tracked findings.
- `GET /findings/{finding_id}` - Retrieve a finding and its audit history.
- `PATCH /findings/{finding_id}/status` - Update finding status and record an audit event.

The findings list supports an optional status filter.

The status update request accepts:

- `status` - Required lifecycle status.
- `note` - Optional audit note, maximum 2,000 characters.

### 31.5 Audit History

Each lifecycle event records:

- Event ID.
- Previous status.
- New status.
- Audit note.
- Creation timestamp.

Initial registration creates an OPEN event.

Subsequent status changes create additional audit events. This provides a chronological record of finding workflow activity.

### 31.6 Frontend Integration

Created:

- `frontend/src/components/FindingLifecycle.jsx`
- `frontend/src/components/FindingLifecycle.css`

Updated `frontend/src/App.jsx` to integrate the lifecycle component.

Implemented:

- Lifecycle status summary cards.
- Finding status filters.
- Finding details and risk information.
- Status transition controls.
- Optional remediation/audit notes.
- Audit history display.
- Loading, error, and empty states.
- Persistent status display after browser refresh.

Existing Security Scanner, Analyst Mode, risk dashboard, JSON export, and Scan History and Comparison features were retained.

### 31.7 CORS Configuration

Updated `backend/main.py` to include PATCH in the allowed CORS methods.

The local development frontend can now send status-update requests to the FastAPI backend.

Allowed methods include:

- GET
- POST
- PATCH
- OPTIONS

This resolved the browser preflight failure that initially returned HTTP 400 for OPTIONS requests.

### 31.8 Manual Verification

Verified locally using a mock S3 finding:

- Finding ID: 1
- Bucket: sentinelai-demo-bucket
- Region: ap-south-1
- Source: mock_data
- Initial lifecycle status: OPEN
- Prototype risk score: 90/100
- Severity: HIGH

Successfully tested:

1. OPEN -> ACKNOWLEDGED
2. ACKNOWLEDGED -> IN_PROGRESS
3. IN_PROGRESS -> RESOLVED

Verified that:

- All four audit events appeared in chronological history.
- Audit notes were saved.
- The current status updated correctly.
- The resolved state persisted after browser refresh.
- Resolved findings displayed no further transition controls.

These tests validate the local mock workflow, not a real AWS security remediation.

### 31.9 Automated Testing

Command:

`python -m pytest`

Final result:

**118 passed, 0 failed, 1 non-blocking warning.**

The warning is a Starlette deprecation notice concerning the installed `httpx` integration with `starlette.testclient`.

Relevant test modules:

- `tests/test_finding_lifecycle.py`
- `tests/test_finding_routes.py`
- `tests/test_main.py`

### 31.10 Frontend Build Verification

Command:

`npm run build`

Result: Successful Vite production build.

- 20 modules transformed.
- CSS bundle generated successfully.
- JavaScript bundle generated successfully.
- Zero build errors.

### 31.11 Current Limitations

- Findings originate from local mock scan data.
- No live AWS resources are scanned or modified.
- RESOLVED is terminal in the current status transition workflow.
- Lifecycle status is separate from the scanner's PASS/WARNING result.
- Risk scores remain prototype heuristics.
- The lifecycle interface depends on the local FastAPI backend.

### 31.12 Next Steps

- Review the complete Git diff.
- Verify all modified and newly created files.
- Ensure SQLite databases, virtual environments, and generated build files are not staged.
- Commit and push the verified Day 6 milestone.
- Continue improving SentinelAI's security investigation and remediation workflows.

---

# Day 7 � Security Investigation Workspace

## 32.1 Objective

Build a local Security Investigation Workspace that allows analysts to investigate existing security findings, record classified notes, attach evidence records, track investigation status, and maintain an event timeline.

The implementation uses local SQLite storage and the existing FastAPI backend.

No live AWS resources are accessed or modified.

## 32.2 Investigation Architecture

The investigation workflow connects an existing finding to an investigation record.

Each investigation contains:

- Finding ID linking it to an existing security finding.
- Investigation title and objective.
- Current investigation status.
- Analyst notes.
- Evidence records.
- Automatically generated timeline events.
- Creation and update timestamps.

The investigation system uses the existing database connection and database path configuration from `scan_history.py`.

## 32.3 Database Tables

Created four SQLite tables:

1. `investigations`
2. `investigation_evidence`
3. `investigation_notes`
4. `investigation_events`

Relationships:

- An investigation references `finding_lifecycle.id`.
- Evidence records reference their investigation.
- Analyst notes reference their investigation.
- Timeline events reference their investigation.
- Foreign-key cascade deletion is configured for dependent records.

The existing finding lifecycle and scan history tables were retained.

## 32.4 Investigation Status Lifecycle

Supported statuses:

- OPEN
- IN_PROGRESS
- COMPLETED

Valid transitions:

- OPEN -> IN_PROGRESS
- IN_PROGRESS -> OPEN
- IN_PROGRESS -> COMPLETED

COMPLETED is terminal. Completed investigations cannot be reopened.

Every successful status change updates the investigation timestamp and creates a timeline event.

## 32.5 Analyst Record Classification

Analyst notes and evidence support three classifications:

- CONFIRMED_FACT
- HYPOTHESIS
- RECOMMENDATION

These classifications distinguish verified observations from assumptions and proposed actions.

Evidence source types:

- MOCK
- LOG
- CONFIGURATION
- OBSERVATION

The MOCK source explicitly identifies development evidence that is not proof of a real security incident.

## 32.6 Backend Implementation

Created:

- `backend/investigation_schemas.py`
- `backend/services/investigation.py`
- `backend/routes/investigations.py`

Updated:

- `backend/main.py`

Pydantic schemas validate investigation creation, status updates, analyst notes, and evidence records.

The service layer handles SQLite persistence, valid status transitions, and automatic timeline event creation.

## 32.7 API Endpoints

Implemented the following endpoints:

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/investigations/` | List investigations |
| POST | `/investigations/findings/{finding_id}` | Create investigation for a finding |
| GET | `/investigations/{investigation_id}` | Retrieve investigation details |
| PATCH | `/investigations/{investigation_id}/status` | Update investigation status |
| POST | `/investigations/{investigation_id}/notes` | Add classified analyst note |
| POST | `/investigations/{investigation_id}/evidence` | Add classified evidence |

The listing endpoint also supports an optional `finding_id` filter.

## 32.8 Frontend Implementation

Created:

- `frontend/src/components/InvestigationWorkspace.jsx`
- `frontend/src/components/InvestigationWorkspace.css`

Updated:

- `frontend/src/App.jsx`

Integrated the workspace into the existing SentinelAI sidebar and dashboard.

Frontend functionality includes:

- Investigation status summary cards.
- Investigation creation linked to an existing finding.
- Investigation listing and status filtering.
- Investigation detail view.
- Status transition controls.
- Classified analyst note creation.
- Evidence creation and source references.
- Investigation timeline.
- Loading, error, success, and empty states.
- Local development mode notice.
- Responsive layout.

Existing Security Scanner, Finding Lifecycle, Scan History, and Analyst Mode components were retained.

## 32.9 Manual Browser Verification

Verified locally using the existing mock S3 Bucket Policy finding.

Linked finding:

- Finding ID: 1
- Bucket: `sentinelai-demo-bucket`
- Region: `ap-south-1`
- Source: `mock_data`
- Finding lifecycle status: RESOLVED

Created investigation:

- Investigation ID: 1
- Title: Review S3 Bucket Wildcard Principal
- Initial status: OPEN

Successfully tested:

1. Created an investigation linked to finding ID 1.
2. Added a HYPOTHESIS analyst note.
3. Added a HYPOTHESIS evidence record.
4. Verified automatic timeline events for creation, note addition, and evidence addition.
5. Changed status from OPEN to IN_PROGRESS.
6. Verified the status-change event and transition note.
7. Changed status from IN_PROGRESS to COMPLETED.
8. Verified the completed state and terminal status behavior.
9. Verified that analyst notes and evidence remained available after status changes.

The linked finding remained RESOLVED throughout the investigation workflow.

These tests validate the local mock investigation workflow, not a real AWS security incident or live evidence collection.

## 32.10 Automated Backend Testing

Added:

- `tests/test_investigation.py`
- `tests/test_investigation_routes.py`

Final command:

`python -m pytest`

Result:

**147 passed, 0 failed, 1 non-blocking warning.**

The warning is a Starlette deprecation notice concerning the installed `httpx` integration with `starlette.testclient`.

## 32.11 Frontend Build Verification

Command:

`npm --prefix frontend run build`

Result: Successful Vite production build.

- 22 modules transformed.
- CSS bundle generated successfully.
- JavaScript bundle generated successfully.
- Zero build errors.

`git diff --check` completed without whitespace errors. Git displayed a non-blocking LF/CRLF line-ending warning for `frontend/src/App.jsx`.

## 32.12 Current Limitations

- Investigation records are stored locally in SQLite.
- Findings originate from local mock scan data.
- MOCK evidence is not independently verified evidence.
- No live AWS resources are scanned or modified.
- The investigation workflow does not independently validate effective S3 permissions.
- COMPLETED investigations cannot be reopened.
- No external incident-management integrations are implemented.

## 32.13 Next Steps

- Review the complete Day 7 Git diff.
- Verify handbook changes and all new files.
- Ensure SQLite databases, virtual environments, and generated build files are not staged.
- Stage only the intended Day 7 source, test, frontend, and documentation files.
- Commit and push the verified Day 7 milestone.
- Continue improving investigation analysis and evidence handling.

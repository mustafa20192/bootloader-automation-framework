# CI/CD Setup Guide

## GitHub Actions Integration

The framework includes pre-configured GitHub Actions workflows for automated testing and deployment.

## Workflows

### 1. Test Workflow (`.github/workflows/test.yml`)

Runs on every push and pull request.

**Features**:
- Multi-platform testing (Linux, Windows, macOS)
- Python version matrix (3.8, 3.9, 3.10, 3.11)
- Code coverage reporting
- HTML report generation
- Artifact upload

**Triggered by**:
- Push to `main` or `develop` branches
- Pull requests
- Daily scheduled runs (00:00 UTC)

### 2. Documentation Workflow (`.github/workflows/docs.yml`)

Generates and deploys documentation to GitHub Pages.

**Triggered by**:
- Push to `main` branch
- Manual workflow dispatch

### 3. Release Workflow (`.github/workflows/release.yml`)

Creates releases and publishes to PyPI.

**Triggered by**:
- Git tags matching `v*` pattern

## Setup Steps

### 1. Enable GitHub Actions

1. Go to your repository settings
2. Navigate to "Actions" → "General"
3. Enable "Allow all actions and reusable workflows"
4. Save settings

### 2. Configure Secrets

Add the following secrets to your repository:

#### For PyPI Publishing (Optional)

1. Go to "Settings" → "Secrets and variables" → "Actions"
2. Add new repository secret:
   - Name: `PYPI_TOKEN`
   - Value: Your PyPI API token

#### For Codecov (Optional)

1. Sign up at [codecov.io](https://codecov.io)
2. Add your repository
3. Get the upload token
4. Add secret:
   - Name: `CODECOV_TOKEN`
   - Value: Your Codecov token

### 3. Enable GitHub Pages

1. Go to "Settings" → "Pages"
2. Source: "Deploy from a branch"
3. Branch: `gh-pages` / root
4. Save

## Running Tests Locally

### Install Test Dependencies

```bash
pip install -r requirements.txt
pip install pytest-cov flake8 black
```

### Run Test Suite

```bash
# All tests
pytest tests/ -v

# With coverage
pytest tests/ --cov=bootloader_sim --cov-report=html

# With HTML report
pytest tests/ --html=report.html --self-contained-html

# Specific test file
pytest tests/test_boot_sequence.py -v
```

### Code Quality Checks

```bash
# Linting
flake8 bootloader_sim/ tests/ utils/

# Code formatting
black bootloader_sim/ tests/ utils/

# Type checking (optional)
mypy bootloader_sim/
```

## Viewing Test Reports

### Local Reports

After running tests with `--html` flag:
```bash
# Open in browser
firefox report.html  # Linux
open report.html     # macOS
start report.html    # Windows
```

### CI Reports

1. Go to "Actions" tab in your repository
2. Select a workflow run
3. Download artifacts
4. Extract and open `report.html`

## Test Coverage

### Generate Coverage Report

```bash
pytest tests/ --cov=bootloader_sim --cov-report=html
```

### View Coverage

```bash
# Open coverage report
open htmlcov/index.html
```

### Coverage Requirements

- Minimum coverage: 90%
- Target coverage: 95%+
- Critical paths: 100%

## Continuous Integration Best Practices

### 1. Fast Feedback

- Tests run in <5 minutes
- Parallel test execution across platforms
- Early failure detection

### 2. Comprehensive Testing

- Unit tests for all components
- Integration tests for workflows
- Edge case coverage

### 3. Artifact Preservation

- Test reports saved for every run
- Coverage reports archived
- Logs available for debugging

### 4. Automated Quality Checks

- Linting enforcement
- Code formatting validation
- Coverage thresholds

## Custom CI Environments

### Jenkins

```groovy
pipeline {
    agent any
    stages {
        stage('Test') {
            steps {
                sh 'pip install -r requirements.txt'
                sh 'pytest tests/ -v --html=report.html'
            }
        }
        stage('Report') {
            steps {
                publishHTML([
                    reportDir: '.',
                    reportFiles: 'report.html',
                    reportName: 'Test Report'
                ])
            }
        }
    }
}
```

### GitLab CI

```yaml
test:
  image: python:3.11
  script:
    - pip install -r requirements.txt
    - pytest tests/ -v --html=report.html
  artifacts:
    paths:
      - report.html
    expire_in: 1 week
```

### Azure Pipelines

```yaml
trigger:
  - main
  - develop

pool:
  vmImage: 'ubuntu-latest'

steps:
- task: UsePythonVersion@0
  inputs:
    versionSpec: '3.11'
- script: |
    pip install -r requirements.txt
    pytest tests/ -v --html=report.html
  displayName: 'Run tests'
```

## Troubleshooting

### Tests Failing in CI but Passing Locally

1. Check Python version compatibility
2. Verify dependencies are installed
3. Check file path differences (Windows vs Linux)
4. Review CI logs for environment differences

### Slow Test Execution

1. Parallelize tests: `pytest -n auto`
2. Skip slow tests in quick runs: `pytest -m "not slow"`
3. Use test fixtures efficiently
4. Cache dependencies

### Coverage Issues

1. Ensure all source files are tracked
2. Check coverage configuration in `.coveragerc`
3. Verify test discovery is finding all tests
4. Review excluded paths

## Monitoring and Alerts

### Setup Status Badges

Add to README.md:

```markdown
![Tests](https://github.com/mustafa20192/bootloader-automation-framework/workflows/Bootloader%20Tests/badge.svg)
![Coverage](https://codecov.io/gh/mustafa20192/bootloader-automation-framework/branch/main/graph/badge.svg)
```

### Email Notifications

Configure in GitHub repository settings:
- Settings → Notifications
- Enable email alerts for workflow failures

### Slack Integration

Use GitHub App for Slack to receive workflow notifications.

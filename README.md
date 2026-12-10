# SpendWise – Personal Expense Tracker with CI/CD

SpendWise is a full-stack personal expense tracking application developed alongside an integrated DevOps pipeline. It allows users to record income and expenses, manage transactions, and monitor their financial summaries.

The project demonstrates how modern DevOps tools can be integrated into the software development lifecycle, from source control and automated testing to security scanning, infrastructure management, deployment, and monitoring.

## Features

- Add and delete income and expense transactions.
- Categorize and filter transactions.
- View total income, expenses, and current balance.
- View financial summaries and recent transactions.
- Monitor backend and Redis health.
- Expose application metrics for Prometheus monitoring.

## Technology Stack

| Layer | Technologies |
|---|---|
| Frontend | Vue.js 3, Vite, Vue Router, Axios |
| Backend | Python, FastAPI, Pydantic |
| Database | Redis |
| Testing | Pytest, Fakeredis |
| Code Quality | Ruff, ESLint |
| Version Control | Git, GitHub |

## DevOps Tools and Implementation

This project integrates five DevOps tools:

### 1. GitHub Actions – Continuous Integration
- Automates backend and frontend validation.
- Runs backend linting and automated tests.
- Installs frontend dependencies, runs ESLint, and builds the application.
- Executes the pipeline on configured pushes and pull requests.

### 2. Trivy – Security Scanning
- Scans the repository filesystem for vulnerabilities, exposed secrets, and configuration issues.
- Checks HIGH and CRITICAL severity findings.
- Fails the security job when qualifying findings are detected.

### 3. Pulumi – Infrastructure as Code
- Uses Python to define infrastructure-related resources.
- Uses the Pulumi Command provider to manage local deployment directories.
- Uses Pulumi's local state backend.

### 4. Ansible – Configuration Management and Deployment
- Automates local deployment configuration.
- Installs and configures Nginx.
- Ensures Redis and the FastAPI backend service are running.
- Deploys the built frontend.
- Configures Nginx reverse proxy routes.
- Deploys the Prometheus configuration.

### 5. Prometheus – Monitoring
- Collects metrics from the Prometheus server and SpendWise API.
- Scrapes the backend `/metrics` endpoint.
- Monitors application availability and runtime metrics.
- Uses a 15-second scrape interval.

## Architecture

```text
                 Developer
                     |
                     v
                Git / GitHub
                     |
                     v
              GitHub Actions
               /          \
              v            v
        Backend Tests    Frontend Build
              |
              v
          Trivy Scan
              |
              v
       Pulumi (Local IaC)
              |
              v
       Ansible Deployment
              |
              v
          Nginx Server
              |
              v
        Vue.js Frontend
              |
              v
          FastAPI API
              |
              v
             Redis

       Prometheus
            |
            v
     FastAPI /metrics
```

## Repository Structure

```text
SpendWise/
├── .github/
│   └── workflows/
│       └── ci.yml
├── backend/
│   └── app/
│       ├── config.py
│       ├── main.py
│       ├── metrics.py
│       ├── models.py
│       ├── redis_client.py
│       └── repository.py
├── frontend/
│   ├── src/
│   ├── package.json
│   └── vite.config.js
├── deployment/
│   └── prometheus/
│       └── prometheus.yml
├── infrastructure/
│   ├── ansible/
│   │   ├── inventory.ini
│   │   ├── site.yml
│   │   └── templates/
│   └── pulumi/
│       ├── Pulumi.yaml
│       ├── Pulumi.dev.yaml
│       ├── requirements.txt
│       └── __main__.py
├── tests/
├── .env.example
├── .gitignore
└── README.md
```

## Local Deployment

The current implementation is designed for a local Ubuntu environment running through WSL2 on Windows.

### Prerequisites

- Git
- Python
- Node.js and npm
- Redis
- Pulumi CLI
- Ansible
- Nginx
- Prometheus

### Build the frontend

```bash
cd frontend
npm ci
npm run lint
npm run build
cd ..
```

### Apply local infrastructure configuration

```bash
pulumi login --local
cd infrastructure/pulumi
pulumi up
cd ../..
```

### Deploy using Ansible

```bash
ansible-playbook \
  -i infrastructure/ansible/inventory.ini \
  infrastructure/ansible/site.yml -K
```

The Ansible deployment uses the local service and filesystem configuration defined in the repository. Review the service template paths if deploying under a different Linux user or directory.

## Application Endpoints

| Endpoint | Description |
|---|---|
| `GET /health` | API and Redis health check |
| `GET /metrics` | Prometheus metrics |
| `GET /api/categories` | Retrieve transaction categories |
| `GET /api/summary` | Retrieve financial summary |
| `GET /api/transactions` | Retrieve and filter transactions |
| `POST /api/transactions` | Create a transaction |
| `DELETE /api/transactions/{tx_id}` | Delete a transaction |

## Monitoring

After local deployment, the following endpoints can be accessed from the deployment machine:

- Application: http://localhost/
- Prometheus Targets: http://localhost:9090/targets
- Prometheus Graph: http://localhost:9090/classic/graph
- Backend API documentation: http://localhost:8000/docs

Example Prometheus query:

```promql
up{job="spendwise-api"}
```

A value of `1` indicates that Prometheus can successfully scrape the SpendWise API.

## Testing

Backend tests are implemented using Pytest, with Fakeredis providing an isolated Redis-compatible test environment.

Frontend validation includes ESLint and a Vite production build.

GitHub Actions runs the configured backend, frontend, and security checks automatically.

## Project Scope and Limitations

- The current deployment targets a local WSL2 environment; it is not a public cloud deployment.
- Pulumi manages local deployment directories using the Command provider; it does not provision cloud infrastructure.
- GitHub Actions performs continuous integration and security scanning. The Ansible deployment is currently executed separately on the local machine.
- The initial application does not implement user authentication.

## Contributors

Developed as an academic DevOps project at Vidyavardhaka College of Engineering (VVCE), Mysuru.

---

**SpendWise – Track Expenses. Understand Spending.**

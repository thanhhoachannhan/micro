# CI/CD Pipeline

Automated CI/CD pipeline using GitHub Actions.

## Workflows

### Main Pipeline (`ci-cd.yml`)

Triggers on:
- Push to `main` or `develop` branches
- Pull requests to `main`

Stages:
1. **Test**: Run pytest for all services
2. **Lint**: Black, isort, ruff
3. **Build**: Build and push Docker images
4. **Deploy Staging**: Auto-deploy to staging (on `develop`)
5. **Deploy Production**: Manual approval required (on `main`)
6. **Security**: Trivy vulnerability scanning

## Setup

### 1. Repository Secrets

Add these secrets in GitHub repository settings:

```
GITHUB_TOKEN           # Automatically provided
KUBECONFIG_STAGING     # Base64 encoded kubeconfig for staging
KUBECONFIG_PRODUCTION  # Base64 encoded kubeconfig for production
SLACK_WEBHOOK          # Slack webhook URL for notifications (optional)
```

To encode kubeconfig:
```bash
cat ~/.kube/config | base64
```

### 2. Docker Registry

Images are pushed to GitHub Container Registry (ghcr.io).

Enable "Improved container support" in repository settings.

### 3. Environments

Configure environments in repository settings:
- `staging`: Auto-deploy from `develop` branch
- `production`: Manual approval required, deploys from `main`

## Branching Strategy

```
main (production)
  ↑
develop (staging)
  ↑
feature/* (PR to develop)
```

**Workflow:**
1. Create feature branch from `develop`
2. Make changes and create PR to `develop`
3. CI runs tests and lints
4. After merge, auto-deploy to staging
5. Test on staging
6. Create PR from `develop` to `main`
7. After merge and approval, deploy to production

## Local Testing

Before pushing, test locally:

```bash
# Run tests
cd services/auth
uv run pytest

# Run linting
black services/
isort services/
ruff check services/

# Build Docker image
cd services/auth
docker build -t auth-service:test .
```

## Manual Deployment

If needed, deploy manually:

```bash
# Deploy to staging
kubectl apply -f k8s/ --context=staging

# Deploy to production
kubectl apply -f k8s/ --context=production
```

## Monitoring Deployments

View workflow runs:
- GitHub repository → Actions tab
- Click on workflow run to see logs
- Check each job for details

Check deployment status:
```bash
kubectl get deployments -n microservices
kubectl rollout status deployment/auth-service -n microservices
```

## Rollback

If deployment fails:

```bash
# Rollback via kubectl
kubectl rollout undo deployment/auth-service -n microservices

# Or trigger re-deployment of previous commit
git revert HEAD
git push
```

## Future Enhancements

- [ ] Add integration tests to CI
- [ ] Implement blue-green deployment
- [ ] Add performance testing
- [ ] Implement canary deployment
- [ ] Add automated rollback on failure
- [ ] Integrate with ArgoCD for GitOps
- [ ] Add cost optimization checks
- [ ] Implement multi-region deployment


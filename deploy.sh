#!/usr/bin/env bash
set -euo pipefail

NAMESPACE="bh9gxf"
RELEASE_NAME="bh9gxfhw"
CHART_DIR="./helm/bh9gxfhw"

echo "==> Ensuring namespace '${NAMESPACE}' exists..."
kubectl create namespace "${NAMESPACE}" --dry-run=client -o yaml | kubectl apply -f -

echo "==> Linting Helm chart..."
helm lint "${CHART_DIR}"

echo "==> Deploying Helm release '${RELEASE_NAME}' into namespace '${NAMESPACE}'..."
helm upgrade --install "${RELEASE_NAME}" "${CHART_DIR}" \
  --namespace "${NAMESPACE}"

echo "==> Helm release status:"
helm status "${RELEASE_NAME}" -n "${NAMESPACE}"

echo "==> Current resources in namespace '${NAMESPACE}':"
kubectl get all,hpa,configmap -n "${NAMESPACE}"

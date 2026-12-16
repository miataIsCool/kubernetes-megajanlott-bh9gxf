\# Kubernetes Homework – Two-Tier Web Application (`bh9gxf`)



\## 1. Project Overview



This repository contains a containerized two-tier web application deployed on a 5-node Kubernetes cluster (1 control-plane node and 4 worker nodes). The project demonstrates containerization, Kubernetes deployments and services, ConfigMap-based configuration, automated load generation, Horizontal Pod Autoscaling (HPA), self-healing fault tolerance, rolling updates, and Helm chart packaging.



\### Key Configuration



| Parameter | Value |

| :--- | :--- |

| \*\*Namespace / Neptun ID\*\* | `bh9gxf` |

| \*\*Docker Hub Repository\*\* | `miataiscool/python-homework` (`1.0`, `2.0`) |

| \*\*Backend Service (`ClusterIP`)\*\* | `python-backend:5371` |

| \*\*Frontend Service (`NodePort`)\*\* | `nginx-frontend:80` -> `NodePort 31487` |

| \*\*External Access URL\*\* | `http://10.254.0.88:31487` |

| \*\*Helm Chart \& Release Name\*\* | `bh9gxfhw` (`./helm/bh9gxfhw`) |



\---



\## 2. Architecture



```text

&#x20;                      External Client / curl

&#x20;                                |

&#x20;                   \[http://10.254.0.88:31487](http://10.254.0.88:31487)

&#x20;                                |

&#x20;                                v

&#x20;                 +-----------------------------+

&#x20;                 |  Service: nginx-frontend    |

&#x20;                 |  Type: NodePort (80:31487)  |

&#x20;                 +-----------------------------+

&#x20;                                |

&#x20;                                v

&#x20;                 +-----------------------------+

&#x20;                 | Deployment: nginx-frontend  |

&#x20;                 |  (Static HTML + Reverse     | <--- ConfigMap: nginx-config

&#x20;                 |   Proxy for /api/ \& /health)|

&#x20;                 +-----------------------------+

&#x20;                                |

&#x20;                     http://python-backend:5371

&#x20;                                |

&#x20;                                v

&#x20;                 +-----------------------------+

&#x20;                 |  Service: python-backend    |

&#x20;                 |  Type: ClusterIP (5371)     |

&#x20;                 +-----------------------------+

&#x20;                       ^                 |

&#x20;                       |                 v

&#x20;  +--------------------+    +-----------------------------+

&#x20;  |                         | Deployment: python-backend  |

&#x20;  |  Load Traffic           | Replicas: 2..5 (HPA target  | <--- HPA: python-hpa

&#x20;  |  (/api/compute)         | 50% CPU utilization)        |      (min: 2, max: 5)

&#x20;  |                         +-----------------------------+

+-------------------------------+

| Deployment:                   |

| python-load-generator         | <--- ConfigMap: load-generator-config

| (APP\_MODE=load-generator)     |

+-------------------------------+

```



\### Repository Structure



```text

kubernetes-homework/

├── python-app/

│   ├── app.py                        # Dual-mode Python app (server \& load-generator)

│   ├── requirements.txt              # Python dependencies (Flask, requests)

│   └── Dockerfile                    # Container image definition

├── nginx/

│   ├── index.html                    # Static frontend HTML page

│   └── nginx.conf                    # Nginx reverse proxy configuration

├── k8s/                              # Standalone Kubernetes YAML manifests

│   ├── namespace.yaml

│   ├── python-deployment.yaml

│   ├── python-service.yaml

│   ├── python-hpa.yaml

│   ├── nginx-configmap.yaml

│   ├── nginx-deployment.yaml

│   ├── nginx-service.yaml

│   ├── load-generator-configmap.yaml

│   └── load-generator-deployment.yaml

├── helm/

│   └── bh9gxfhw/                     # Parameterized Helm chart

│       ├── Chart.yaml

│       ├── values.yaml

│       └── templates/

│           ├── python-deployment.yaml

│           ├── python-service.yaml

│           ├── python-hpa.yaml

│           ├── nginx-configmap.yaml

│           ├── nginx-deployment.yaml

│           ├── nginx-service.yaml

│           ├── load-generator-configmap.yaml

│           └── load-generator-deployment.yaml

├── screenshots/                      # Terminal outputs and test screenshots

├── deploy.sh                         # Automated Helm deployment script

└── README.md

```



\---



\## 3. Build and Deployment Instructions



\### 3.1 Building and Pushing the Docker Images



The Python application runs in two modes controlled by the `APP\_MODE` environment variable (`server` and `load-generator`).



```bash

\# Build and push version 1.0

docker build -t miataiscool/python-homework:1.0 ./python-app

docker push miataiscool/python-homework:1.0



\# Build and push version 2.0 (used for rolling update)

docker build -t miataiscool/python-homework:2.0 ./python-app

docker push miataiscool/python-homework:2.0

```



\### 3.2 Manual Deployment with `kubectl`



```bash

kubectl apply -f k8s/namespace.yaml

kubectl apply -f k8s/

kubectl get all,hpa,configmap -n bh9gxf

```



\### 3.3 Automated Deployment with Helm (`deploy.sh`)



The `deploy.sh` script ensures the `bh9gxf` namespace exists, validates the chart with `helm lint`, installs or upgrades the `bh9gxfhw` release, and displays the status of all created resources.



```bash

chmod +x deploy.sh

./deploy.sh

```



\---



\## 4. Functional Verification



All endpoints were tested through the Nginx frontend NodePort (`http://10.254.0.88:31487`):



```bash

curl -s \[http://10.254.0.88:31487/](http://10.254.0.88:31487/) | grep "<h1>"

curl -s \[http://10.254.0.88:31487/api/message](http://10.254.0.88:31487/api/message)

curl -s \[http://10.254.0.88:31487/api/info](http://10.254.0.88:31487/api/info)

curl -s "\[http://10.254.0.88:31487/api/compute?seconds=3](http://10.254.0.88:31487/api/compute?seconds=3)"

curl -s \[http://10.254.0.88:31487/health](http://10.254.0.88:31487/health)

```



\- `GET /` returned the static HTML frontend with interactive API test buttons.

\- `GET /api/message` returned the JSON greeting along with the serving pod hostname.

\- `GET /api/info` returned the pod hostname, application version, and current timestamp.

\- `GET /api/compute?seconds=3` ran a CPU-intensive calculation for 3 seconds and returned the measured duration.

\- `GET /health` returned `{"status": "healthy"}` (used by Kubernetes liveness and readiness probes).



!\[Functional curl tests](screenshots/curl-tests.png)



\---



\## 5. Resource Monitoring and Autoscaling (HPA)



The `python-hpa` HorizontalPodAutoscaler targets `python-backend` (`requests: 100m CPU, 128Mi RAM`, `limits: 500m CPU, 256Mi RAM`) with a target of \*\*50% average CPU utilization\*\*, `minReplicas: 2`, and `maxReplicas: 5`.



Workload levels were controlled by updating `k8s/load-generator-configmap.yaml` and restarting the `python-load-generator` pod, while monitoring with `kubectl top nodes`, `kubectl top pods -n bh9gxf`, `kubectl get hpa -n bh9gxf -w`, and `kubectl describe hpa python-hpa -n bh9gxf`.



| Experiment | `REQUEST\_INTERVAL` | `COMPUTE\_DURATION` | `CONCURRENT\_REQUESTS` | Observed Result |

| :--- | :---: | :---: | :---: | :--- |

| \*\*Low Load\*\* | `15s` | `0.5s` | `1` | Backend CPU stayed well below 50%; HPA maintained \*\*2 replicas\*\*. |

| \*\*Medium Load\*\* | `4s` | `1s` | `2` | Backend CPU usage increased noticeably compared to low load. |

| \*\*High Load (Scale Up)\*\* | `1s` | `10s` | `10` | CPU utilization spiked above 300% (`315%/50%`); HPA scaled `python-backend` up to the configured maximum of \*\*5 replicas\*\*. |

| \*\*Workload Reduction (Scale Down)\*\* | Stopped / `15s` | `0.5s` | `1` | CPU dropped to `1%/50%`. After Kubernetes' default 5-minute (`300s`) stabilization window, HPA scaled down gradually (`5 -> 3 -> 2` replicas). |



!\[HPA Scale Up](screenshots/hpa-scaleup.png)

!\[HPA Scale Down](screenshots/hpa-scaledown.png)



\---



\## 6. Fault Tolerance (Self-Healing)



\### 6.1 Python Backend Pod Deletion



Deleted one running `python-backend` pod:



```bash

PYTHON\_POD=$(kubectl get pods -n bh9gxf -l app=python-backend -o jsonpath='{.items\[0].metadata.name}')

kubectl delete pod "$PYTHON\_POD" -n bh9gxf

kubectl get pods -n bh9gxf -w

```



\- \*\*Observation:\*\* The Deployment's ReplicaSet immediately scheduled a replacement pod to maintain the desired replica count. Meanwhile, the remaining `python-backend` pod continued serving `/api/message` and `/api/info` via Nginx with zero downtime.



\### 6.2 Nginx Frontend Pod Deletion



Deleted the running `nginx-frontend` pod:



```bash

NGINX\_POD=$(kubectl get pods -n bh9gxf -l app=nginx-frontend -o jsonpath='{.items\[0].metadata.name}')

kubectl delete pod "$NGINX\_POD" -n bh9gxf

kubectl get pods -n bh9gxf -w

```



\- \*\*Observation:\*\* Kubernetes automatically created a new `nginx-frontend` pod, which reached `1/1 Running` within seconds and restored full access to the frontend HTML page and reverse proxy routes.



!\[Fault tolerance pod deletion](screenshots/pod-deletion.png)



\---



\## 7. Application and Configuration Updates



\### 7.1 Updating Nginx HTML via ConfigMap



Modified the `<h1>` heading in `k8s/nginx-configmap.yaml`, applied the manifest, and recreated the Nginx pod so the updated `subPath` mount was loaded:



```bash

sed -i 's/Two-Tier Web Application/Two-Tier Web Application (Updated via ConfigMap)/g' k8s/nginx-configmap.yaml

kubectl apply -f k8s/nginx-configmap.yaml

kubectl delete pod -l app=nginx-frontend -n bh9gxf

curl -s \[http://10.254.0.88:31487/](http://10.254.0.88:31487/) | grep "<h1>"

```



\- \*\*Result:\*\* The frontend immediately served `<h1>Kubernetes Homework - Two-Tier Web Application (Updated via ConfigMap)</h1>`.



\### 7.2 Rolling Update of the Python Backend (`1.0` -> `2.0`)



Updated `python-app/app.py` to return `"Hello from Python v2.0!"`, built and pushed `miataiscool/python-homework:2.0`, and updated the image tag and `APP\_VERSION` environment variable in `k8s/python-deployment.yaml`:



```bash

kubectl apply -f k8s/python-deployment.yaml

curl -s \[http://10.254.0.88:31487/api/message](http://10.254.0.88:31487/api/message)

curl -s \[http://10.254.0.88:31487/api/info](http://10.254.0.88:31487/api/info)

```



\- \*\*Result:\*\* `/api/message` returned `"Hello from Python v2.0!"` and `/api/info` returned `"version": "2.0"`.

\- \*\*Shared Cluster Note:\*\* During peak usage on the shared cluster, all four worker nodes reached \~99% CPU allocation (`Insufficient cpu`), causing newly scheduled pods to temporarily wait in `Pending` state until cluster capacity freed up.



\### 7.3 Updating Load Generator Configuration



Verified during the HPA experiments by updating `load-generator-config` across Low, Medium, and High load profiles and restarting the `python-load-generator` pod.



!\[Nginx and Python v2.0 updates](screenshots/updates-v2.png)



\---



\## 8. Helm Chart Packaging and Lifecycle Testing



All Kubernetes manifests were converted into parameterized Helm templates under `helm/bh9gxfhw/` with configurable values in `values.yaml` (image repositories/tags, replica counts, service ports, resource limits, HPA thresholds, and load generator parameters).



Executed lifecycle commands:



```bash

\# Validate chart syntax and rendered templates

helm lint ./helm/bh9gxfhw

helm template bh9gxfhw ./helm/bh9gxfhw --namespace bh9gxf



\# Deploy via automated script

./deploy.sh



\# Inspect release, upgrade configuration, inspect history, and roll back

helm list -n bh9gxf

helm upgrade bh9gxfhw ./helm/bh9gxfhw -n bh9gxf --set nginx.pageTitle="Kubernetes Homework - Updated via Helm Upgrade"

helm history bh9gxfhw -n bh9gxf

helm rollback bh9gxfhw 1 -n bh9gxf

helm history bh9gxfhw -n bh9gxf

```



\- \*\*Result:\*\*

&#x20; - `helm lint` passed with `0 chart(s) failed`.

&#x20; - `./deploy.sh` deployed Revision 1 cleanly (`STATUS: deployed`).

&#x20; - `helm upgrade` created Revision 2 with the updated title and triggered an automatic Nginx rollout via the `checksum/config` pod annotation.

&#x20; - `helm rollback bh9gxfhw 1` successfully restored Revision 1 as Revision 3, verified via `helm history`.



!\[Helm deployment and lifecycle](screenshots/helm-lifecycle.png)



\---



\## 9. Architecture \& Design Questions



1\. \*\*Why use `ClusterIP` for the Python backend and `NodePort` for the Nginx frontend?\*\*

&#x20;  Using `ClusterIP` keeps the Python backend strictly internal to the cluster so external clients cannot bypass the reverse proxy. Only the Nginx frontend is exposed externally via `NodePort` (`31487`), providing a single controlled entry point for both static assets and `/api/` traffic.



2\. \*\*How does the HorizontalPodAutoscaler decide when to scale up and down?\*\*

&#x20;  HPA continuously polls the Kubernetes Metrics Server and compares each pod's average CPU usage against its configured `resources.requests.cpu` (`100m`). When average utilization exceeds the 50% target, HPA scales up promptly (up to `maxReplicas: 5`). When utilization drops below the target, HPA waits for the default 5-minute (`300s`) stabilization window before scaling down to avoid rapid oscillation (flapping).



3\. \*\*Why did updating the Nginx ConfigMap require a pod restart, and how does the Helm chart improve this?\*\*

&#x20;  In Kubernetes, ConfigMaps mounted with `subPath` (used to mount `nginx.conf` and `index.html` individually without overwriting their parent directories) do not receive automatic in-place updates inside running containers. In the Helm chart, adding a `checksum/config` SHA-256 annotation to the Deployment's pod template automatically triggers a rolling restart whenever the ConfigMap changes during `helm upgrade`.



4\. \*\*What are the advantages of packaging the application as a Helm chart?\*\*

&#x20;  Helm eliminates hardcoded manifests by parameterizing configuration in `values.yaml`, groups all related Kubernetes resources into a single versioned release, and provides built-in `lint`, `upgrade`, `history`, `rollback`, and `uninstall` workflows for reproducible deployments.


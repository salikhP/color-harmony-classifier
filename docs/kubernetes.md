# Kubernetes deployment

## Current homelab: GitOps

The shared infrastructure is managed by Flux in
[`salikhP/homelab`](https://github.com/salikhP/homelab). Edit that repository to
change Gateway API definitions, the NGINX Helm release, the shared Gateway or
deployed applications. Do not repeat the manual installation steps below on
this cluster.

Next, follow the [image publishing guide](images.md), then add the application's
manifests and published image digest to the homelab repository. The remaining
sections document the original manual setup and deployment templates.

## Layout

```text
Internet → VPS Nginx:443
         → VPS loopback HTTP tunnel endpoint
         → SSH connection initiated by the homelab host
         → Kubernetes node:30081
         → shared NGINX Gateway Fabric gateway
         → color-harmony Service:80
         → Streamlit Pod:8501
```

Keep the existing SSH-access tunnel on VPS port 2222 separate from the web tunnel.
The files in `deploy/kubernetes/` are deployment inputs, not evidence that anything
has been installed on the remote cluster.

The shared gateway is installed once. Each additional application needs its own
Deployment, Service, and HTTPRoute, plus a namespace labeled
`pernebek.com/public-route=true`. It can reuse the same gateway and SSH web tunnel.

## 1. Check the cluster tools

Run on `k8s-master` or another machine configured to administer this cluster:

```bash
helm version --short
kubectl get nodes -L kubernetes.io/arch
kubectl get crd gateways.gateway.networking.k8s.io
```

If Helm is missing, install it before continuing. A NotFound response for the
Gateway CRD is expected when Gateway API has not yet been installed.

The application image must support the architecture reported for the worker nodes.
An image built locally on an ARM Mac is not automatically usable on amd64 nodes.

## 2. Install the shared gateway controller

NGINX Gateway Fabric 2.9.1 supports Kubernetes 1.32 and later. Use the standard
Gateway API CRDs associated with that release:

```bash
curl --fail --location --retry 3 --connect-timeout 15 --max-time 300 \
  --output gateway-api-v1.7.0.yaml \
  https://github.com/kubernetes-sigs/gateway-api/releases/download/v1.7.0/standard-install.yaml

# Continue only after the download succeeds.
kubectl apply --server-side -f gateway-api-v1.7.0.yaml

kubectl wait --for=condition=Established --timeout=60s \
  crd/gatewayclasses.gateway.networking.k8s.io \
  crd/gateways.gateway.networking.k8s.io \
  crd/httproutes.gateway.networking.k8s.io

helm upgrade --install ngf oci://ghcr.io/nginx/charts/nginx-gateway-fabric \
  --version 2.9.1 \
  --namespace nginx-gateway --create-namespace \
  --values deploy/kubernetes/gateway/values.yaml \
  --wait --timeout 5m

kubectl get gatewayclass
kubectl get pods -n nginx-gateway
```

Run the Helm command from a checkout containing the deployment files. These files
must be committed and transferred or pulled on the machine running the command.
Do not overwrite existing Gateway API CRDs with force if server-side apply reports
an ownership conflict; inspect the existing installation first.

The direct CRD download avoids Kustomize's short Git-fetch timeout. If the
download fails, stop before running `kubectl apply` and check network access to
GitHub from the VM.

The values select NodePort 30081 for listener port 80 and use
`externalTrafficPolicy: Cluster`, allowing the SSH target node to forward traffic
to a gateway pod on another node. Check that port 30081 is still unallocated before
installation. NodePort may listen on several node interfaces; reachability should
be restricted to the intended homelab network.

## 3. Create the shared HTTP gateway

```bash
kubectl apply -f deploy/kubernetes/gateway/gateway.yaml
kubectl wait --namespace nginx-gateway --for=condition=Programmed gateway/homelab --timeout=5m
kubectl get pods,svc -n nginx-gateway
```

The controller provisions an Nginx data-plane Deployment and Service when the
Gateway is created. Its HTTP listener accepts routes for `*.pernebek.com` from
namespaces with the public-route label. HTTPS will terminate at the VPS.

Before the app route exists, a request to the gateway may return HTTP 404:

```bash
# Run on the homelab host, outside the Multipass VMs.
curl --connect-timeout 5 -I -H 'Host: color.pernebek.com' http://10.210.79.54:30081/
```

A 404 at this stage confirms connectivity but not successful application routing.

## 4. Prepare and deploy the application image

Publish the image built from the project's Dockerfile to a registry accessible by
all worker nodes, using a unique version tag and the correct platform. A private
image also requires an image pull Secret in the `color-harmony` namespace and an
`imagePullSecrets` entry in the Deployment. A local Docker image on a laptop is not
available to the cluster's containerd runtimes.

Set the registry image reference before applying the app Deployment. The checked-in
`color-harmony-classifier:local` value is a placeholder and must be replaced.

```bash
export COLOR_IMAGE=ghcr.io/salikhp/color-harmony-classifier:YOUR_VERSION_TAG

kubectl set image --local \
  -f deploy/kubernetes/app/deployment.yaml \
  app="$COLOR_IMAGE" -o yaml > /tmp/color-harmony-deployment.yaml

kubectl apply -f deploy/kubernetes/app/namespace.yaml
kubectl apply -f /tmp/color-harmony-deployment.yaml
kubectl apply -f deploy/kubernetes/app/service.yaml
kubectl apply -f deploy/kubernetes/app/route.yaml

kubectl rollout status deployment/color-harmony -n color-harmony --timeout=5m
kubectl describe httproute color-harmony -n color-harmony
```

The route should report `Accepted=True` and `ResolvedRefs=True`. The app uses one
replica because browser sessions live in the Streamlit process. Recreate updates
cause a short interruption and reset sessions. Add and test session routing before
scaling replicas. Resource requests and limits are starting values to adjust to the
VM capacity and observed usage.

The route-specific ProxySettingsPolicy disables response buffering and extends
upstream read/send timeouts for interactive sessions. Verify browser WebSocket
connections through the complete proxy chain after configuring the VPS.

## 5. Connect the web tunnel and VPS

Once the app responds from the homelab host through the gateway, add a separate SSH
web tunnel and configure VPS Nginx with HTTPS, preserved Host, and WebSocket upgrade
headers. Keep the VPS web tunnel endpoint bound to loopback. Check the VPS SSH
server's GatewayPorts setting and the actual listener binding: GatewayPorts=yes
can force wildcard binding even when the client requested loopback.

Do not point the app route at the existing port 2222; that tunnel carries SSH.
For future applications, add a DNS hostname pointing to the VPS and an HTTPRoute
attached to `nginx-gateway/homelab`.

## References

- [NGINX Gateway Fabric installation](https://docs.nginx.com/nginx-gateway-fabric/install/helm/)
- [Version compatibility](https://docs.nginx.com/nginx-gateway-fabric/overview/technical-specifications/)
- [Proxy settings](https://docs.nginx.com/nginx-gateway-fabric/traffic-management/proxy-settings/)

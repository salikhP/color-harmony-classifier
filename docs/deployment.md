# Deployment

For deployment to the Multipass Kubernetes cluster, follow
[Kubernetes deployment](kubernetes.md). The Compose setup below is the standalone
alternative and the local container smoke-test environment.

## 1. Run the application container

Requires Docker Engine and the Docker Compose plugin. Run from the repository root:

```bash
docker compose up -d --build --wait
docker compose ps
curl --fail http://127.0.0.1:8502/_stcore/health
```

Open [http://127.0.0.1:8502](http://127.0.0.1:8502) on the Docker host. Port 8502
is bound to loopback; other machines cannot connect to it directly.
The app listens on port 8501 inside its container.

To use a different host port:

```bash
COLOR_PORT=8510 docker compose up -d --build --wait
```

Use the same `COLOR_PORT` value on subsequent `up` commands to keep that mapping.

The image includes the application, source modules, and SVG assets. It runs as
user `app` (UID 10001), has a health check, and restarts after a crash or host
reboot when the Docker daemon starts. Enable the Docker daemon at boot on the
deployment host. Containers that were manually stopped stay stopped until started.

Runtime versions are pinned in `requirements-docker.txt`; transitive dependency
versions are resolved at build time. Update the pins when upgrading dependencies.

### Update

After transferring or pulling the desired application revision:

```bash
docker compose up -d --build --wait
```

Each deployment replaces the app container. Browser sessions and unsaved palettes
are held in memory and reset when the container restarts. No database or persistent
volume is required for the current app.

### Logs and shutdown

```bash
docker compose logs --tail=100 app
docker compose logs -f app
docker compose down
```

## 2. Connect the homelab gateway

Target layout for an OpenSSH reverse tunnel:

```text
Internet → VPS Nginx (HTTPS)
         → VPS loopback tunnel endpoint
         → SSH connection initiated by the homelab
         → homelab Nginx gateway
         → application containers
```

The gateway routes by hostname, allowing several applications to share one
SSH tunnel. Before changing the existing forwarding, inspect it on the homelab:

```bash
ps -eo pid,args | grep '[s]sh'
```

Look for the SSH client process with `-R`. Record its remote port, local target,
and VPS destination. A systemd service can supervise that connection and restart
it after a failure; autossh is not required for this layout.

The Nginx configuration depends on the existing forwarding and whether Nginx
runs on the host or in a container.

- Host-based Nginx on the same homelab machine can reach `127.0.0.1:8502`.
- Container-based Nginx needs a shared Docker network with the app; `127.0.0.1`
  inside Nginx refers to its own container.
- Each HTTP reverse-proxy hop must forward the original hostname and support
  WebSocket upgrades for Streamlit.
- HTTPS certificates and renewal are managed at the public VPS entry point.

The application Compose project stays separate from the gateway project, so
additional applications can be deployed and updated independently.

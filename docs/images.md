# Publish the application image

The `Test and publish container` workflow runs tests on pull requests and pushes
to `main`. After tests pass on `main`, it builds a `linux/amd64` image, starts it,
checks Streamlit health, and pushes it to GitHub Container Registry.

The image name is:

```text
ghcr.io/salikhp/color-harmony-classifier:sha-<full-commit-sha>
```

The workflow uses GitHub's automatic `GITHUB_TOKEN` with `packages: write`.
No registry password or personal access token needs to be configured for CI.
It does not modify the homelab repository or deploy anything to Kubernetes.

## First publication

1. Commit and push the application code, Docker files and workflow to `main`.
2. Open the repository's **Actions** tab and select **Test and publish container**.
3. Wait for both jobs to succeed. The run summary contains the image reference.
4. Record the `sha256:...` digest from the `Publish the tested image` step.

New GHCR packages are private by default. Before deploying, choose one:

- Make the package public in its package settings, allowing anonymous pulls.
- Keep it private and configure a Kubernetes image pull Secret in the app's
  namespace. GitHub Git deploy keys do not authenticate container pulls.

Do not commit registry credentials to either repository.

## Deploy through GitOps

Add the application's manifests under `apps/color-harmony/` in
`git@github.com:salikhP/homelab.git`. Set the container image to the published digest:

```yaml
image: ghcr.io/salikhp/color-harmony-classifier@sha256:<published-digest>
```

Commit and push that configuration. Flux reconciles it into the cluster.
Building a newer image does not deploy it until the homelab image reference changes.

The source-repository deployment manifests are initial templates. The homelab
repository is the source of truth for the running cluster.

## References

- [GitHub: publishing Docker images](https://docs.github.com/en/actions/tutorials/publish-packages/publish-docker-images)
- [GitHub Container Registry authentication and visibility](https://docs.github.com/en/packages/working-with-a-github-packages-registry/working-with-the-container-registry)

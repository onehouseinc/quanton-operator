# Run a job on your own image (`customImage`)

By default the Quanton Operator replaces a job's image with its own engine image. To run your
own dependencies, build an image on top of a Quanton engine image and set `spec.customImage`. The
operator then runs your image and keeps everything else as it is: listeners, mTLS, metrics, and
the AI agent.

Needs chart / quanton-controller **2.0.9** or later.

| File | What it is |
|---|---|
| [`Dockerfile`](Dockerfile) | Builds on a Quanton engine image and adds the job script |
| [`custom_image_job.py`](custom_image_job.py) | A small PySpark job baked into the image |
| [`quanton-custom-image.yaml`](quanton-custom-image.yaml) | The `QuantonSparkApplication` that runs it |

## 1. Pick the base image

Build on the engine image that matches the job's `sparkVersion` and accelerator. The operator
configures the job from those two values, so they have to match what is in your image.

| Base image (operator config key) | `sparkVersion` | `spark.quanton.accelerator` |
|---|---|---|
| `quantonSparkImage` | `3.x` | `native` (default, leave unset) |
| `quantonOperatorOpenSourceGlutenImage` | `3.x` | `gluten` |
| `quantonOperatorOpenSourceCometImage` | `3.x` | `comet` |
| `quantonSpark4Image` | `4.x` | `native` (default, leave unset) |
| `quantonOperatorOpenSourceCometSpark4Image` | `4.x` | `comet` |

For a non-default accelerator, set it in the job:

```yaml
spec:
  sparkApplicationSpec:
    sparkConf:
      spark.quanton.accelerator: "comet"
```

## 2. Build and push

Log in to `dist.onehouse.ai` with your Onehouse access token to pull the base image, then:

```bash
docker build -t registry.example.com/my-team/quanton-custom:1.0.0 \
  --build-arg QUANTON_BASE_IMAGE=dist.onehouse.ai/onehouseai/quanton-spark:quanton-operator-release-v0.2.0-al2023 \
  examples/custom-image
docker push registry.example.com/my-team/quanton-custom:1.0.0
```

## 3. Give the job a pull secret

Create a secret for your registry in the job's namespace:

```bash
kubectl create secret docker-registry my-registry-secret \
  --docker-server=registry.example.com \
  --docker-username=<user> \
  --docker-password=<token> \
  -n default
```

List it under `sparkApplicationSpec.imagePullSecrets`. Both forms work:

```yaml
imagePullSecrets:
  - my-registry-secret
# or
imagePullSecrets:
  - name: my-registry-secret
```

When `customImage` is set, the operator does not add its own pull secret. So:

- If your image lives in the Onehouse registry, also list `quanton-operator-docker-secret`.
- If your nodes or the driver's ServiceAccount can already pull from your registry, you can leave
  `imagePullSecrets` out.

## 4. Run

Edit `customImage` in [`quanton-custom-image.yaml`](quanton-custom-image.yaml) to your image, then:

```bash
kubectl apply -f examples/custom-image/quanton-custom-image.yaml
kubectl get quantonsparkapplications
kubectl logs -f quanton-custom-image-example-driver | grep "Custom image job PASSED"
```

Confirm the pods run your image:

```bash
kubectl get pod quanton-custom-image-example-driver -o jsonpath='{.spec.containers[0].image}'
```

## Notes

- `sparkApplicationSpec.image` is still required; keep it set to the Quanton image.
  `customImage` is what runs.
- `driver.image` and `executor.image` are ignored. Driver and executors both run `customImage`.
- Clean up with `kubectl delete -f examples/custom-image/quanton-custom-image.yaml`.

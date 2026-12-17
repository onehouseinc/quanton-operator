# Configuration Reference

All configuration is managed through Helm values. When installing the chart, supply a `onehouse-values.yaml` file (provided by Onehouse) and override any additional parameters as needed.

```bash
helm upgrade --install quanton-operator oci://registry-1.docker.io/onehouseai/quanton-operator \
    --namespace quanton-operator \
    --create-namespace \
    --set "quantonOperator.jobNamespaces={default}" \
    -f onehouse-values.yaml 
```

## Onehouse Configuration
These values are typically pre-populated in the `onehouse-values.yaml` provided by Onehouse. Do not modify them unless instructed by Onehouse support.

> **Note:** Connection parameters (`projectId`, `linkId`, `endpoint`, `metricsEndpoint`, `authToken`) are no longer required in v2.0.0. These are now automatically derived from the mTLS certificate.

| Parameter | Description | Default |
|---|---|---|
| `onehouseConfig.mtls.clientCert` | Client certificate in PEM format for mTLS | `""` |
| `onehouseConfig.mtls.clientKey` | Client private key in PEM format for mTLS | `""` |
| `onehouseConfig.imagePullSecrets.accessToken` | Docker registry access token for pulling Onehouse images | `""` |
| `onehouseConfig.quantonSparkImage` | Quanton Spark runtime image, Spark 3 line | `dist.onehouse.ai/onehouseai/quanton-spark:quanton-operator-release-v0.2.0-al2023` |
| `onehouseConfig.quantonOperatorOpenSourceGlutenImage` | OSS Gluten image, Spark 3 line | `""` |
| `onehouseConfig.quantonOperatorOpenSourceCometImage` | OSS Comet image, Spark 3 line | `""` |
| `onehouseConfig.quantonSpark4Image` | Quanton Spark runtime image, Spark 4 line | `""` |
| `onehouseConfig.quantonOperatorOpenSourceCometSpark4Image` | OSS Comet image, Spark 4 line | `""` |
| `onehouseConfig.enableAIAgent` | Enable AI agent plugin for Spark applications | `true` |

See [Engine and Spark Version Selection](#engine-and-spark-version-selection) for how a job picks one of these images.

### Credentials from an external secret manager

To keep the certificate and access token out of the values file, for example with External Secrets Operator and Argo CD, remove `onehouseConfig.mtls` and `onehouseConfig.imagePullSecrets` from it (or set them to `{}`), and create these Secrets in the release namespace instead:

| Secret | Type | Keys |
|---|---|---|
| `quanton-operator-mtls-secret` | `Opaque` | `client-cert.pem`, `client-key.pem` (PEM) |
| `quanton-operator-docker-secret` | `kubernetes.io/dockerconfigjson` | `.dockerconfigjson` with `auths` for `https://index.docker.io/v1/` and `https://dist.onehouse.ai`, username `onehouseai`, password the access token |

The operator pod mounts `quanton-operator-mtls-secret` and waits until it exists, so with Argo CD create the Secrets in an earlier sync wave.

Operator releases that keep renewed credentials in `quanton-operator-mtls-runtime` and `quanton-operator-docker-runtime` only read the two Secrets above, so the secret manager can refresh them freely. Earlier releases, which never create the `-runtime` Secrets, write renewed credentials back into the two Secrets above. With those releases, create the Secrets once (ESO `refreshPolicy: CreatedOnce`) and keep them out of Argo CD's tracked resources, or a refresh restores an old certificate and the operator stops when it expires.

An existing install that moves its credentials out of the values file loses both Secrets on that `helm upgrade`, because Helm deletes what the chart no longer renders. Create them with the secret manager after the upgrade; until they exist, new operator pods wait in `ContainerCreating`.

The first upgrade from an earlier release to one with the `-runtime` Secrets starts from the certificate in `quanton-operator-mtls-secret`. The earlier operator kept its renewals there, and the same `helm upgrade` replaces them with the certificate in the values file, which may have expired. Download a fresh values file for that upgrade, or copy the current certificate first:

```bash
kubectl get secret quanton-operator-mtls-secret -n <release-namespace> -o json \
  | jq '.metadata = {name: "quanton-operator-mtls-runtime", namespace: .metadata.namespace}' \
  | kubectl apply -f -
```


## Operator Configuration

These values control the behavior and resource allocation of the Quanton Operator.

| Parameter | Description | Default |
|---|---|---|
| `quantonOperator.image` | Operator container image | `dist.onehouse.ai/onehouseai/quanton-controller:2.0.9` |
| `quantonOperator.pullPolicy` | Image pull policy | `IfNotPresent` |
| `quantonOperator.replicas` | Number of operator replicas | `1` |
| `quantonOperator.serviceAccount.name` | Service account name for the operator | `quanton-operator` |

### Resource Limits

| Parameter | Description | Default |
|---|---|---|
| `quantonOperator.resources.requests.cpu` | CPU request for operator pod | `100m` |
| `quantonOperator.resources.requests.memory` | Memory request for operator pod | `256Mi` |
| `quantonOperator.resources.limits.cpu` | CPU limit for operator pod | `500m` |
| `quantonOperator.resources.limits.memory` | Memory limit for operator pod | `512Mi` |

## Job Namespace Configuration

The `jobNamespaces` parameter controls where Spark jobs are allowed to run.

| Parameter | Description | Default |
|---|---|---|
| `quantonOperator.jobNamespaces` | List of namespaces where Spark jobs are permitted | `["default"]` |

**Namespace-restricted mode** (recommended): Specify a list of namespaces. The operator only processes `QuantonSparkApplication` resources in these namespaces and creates the required secrets and RBAC in each.

```yaml
quantonOperator:
  jobNamespaces:
    - data-jobs
    - analytics
```

> **Important:** These namespaces must exist before installing the chart. The chart does not create them automatically. Create them with:
> ```bash
> kubectl create namespace data-jobs
> kubectl create namespace analytics
> ```

**All-namespaces mode**: Set `jobNamespaces` to an empty list. The operator watches all namespaces and auto-creates secrets as needed.

```yaml
quantonOperator:
  jobNamespaces: []
```

## Spark Parameter Masking

The operator sends each QuantonSparkApplication's name, namespace and `sparkApplicationSpec` to the Onehouse control plane, where it is shown in the job's Manifest tab. Before sending, it replaces these values with `***`:

| What | Masked by default |
|---|---|
| `sparkConf` and `hadoopConf` keys containing `secret`, `password`, `passwd`, `pwd`, `passphrase`, `token`, `credential`, `jaas`, an access key (`access.key`, `access_key`, `accesskey`), a private key, `account.key`, an API key, or `.sas.`; plus any key listed in `additionalSparkParamsToMask`. Keys ending in `provider`, `file`, `path` or `class` name a class or file rather than hold a secret, and are not masked unless listed | yes |
| `sparkConf` env keys: `spark.kubernetes.driverEnv.*`, `spark.executorEnv.*`, `spark.yarn.appMasterEnv.*` | yes |
| `sparkConf` JVM options: `spark.driver.extraJavaOptions`, `spark.executor.extraJavaOptions`, `spark.yarn.am.extraJavaOptions` | yes |
| `driver` / `executor` `env[].value`, `envVars` and `javaOptions`, and `env[].value` of their `sidecars`, `initContainers` and `template` containers | yes |
| `arguments` (each argument; the count is kept) | yes, unless `uploadSparkArguments: true` |

Everything else in `sparkApplicationSpec` is sent as written, including `mainApplicationFile`, `mainClass`, image, deps, volumes, pod labels and annotations, and any secret stored under a key the patterns above do not match (for example a JDBC URL with an inline password). Secret *references* (`env[].valueFrom`, `envSecretKeyRefs`, `envFrom`) are sent too, but they carry only names. To pass a credential to a job, store it in a Kubernetes Secret and reference it — only the Secret's name and key reach Onehouse.

| Parameter | Description | Default |
|---|---|---|
| `quantonOperator.additionalSparkParamsToMask` | Additional `sparkConf` / `hadoopConf` key names to mask, by exact name | `[]` |
| `quantonOperator.uploadSparkArguments` | Send job `arguments` as written instead of masked | `false` |

```yaml
quantonOperator:
  additionalSparkParamsToMask:
    - "spark.hadoop.fs.s3a.session.token"
    - "spark.my.custom.credential"
```

## Pod Annotations and Node Selection

These values are applied globally to all Spark driver and executor pods created by the operator.

| Parameter | Description | Default |
|---|---|---|
| `quantonOperator.annotations` | Annotations applied to Spark application pods | `{}` |
| `quantonOperator.nodeSelector` | Node selector labels for Spark driver and executor pods | `{}` |

Example:

```yaml
quantonOperator:
  annotations:
    environment: "production"
    team: "data-engineering"
  nodeSelector:
    node-type: "compute"
```

## Engine and Spark Version Selection

Each job runs on an operator-controlled image. Any `image` you set in the job spec is overridden. The operator picks the image from two fields in the job:

- `spec.sparkApplicationSpec.sparkVersion` — its major version selects the line. Quanton ships `3.5.x` on the Spark 3 line and `4.1.x` on the Spark 4 line.
- `spark.quanton.accelerator` in `sparkConf` — `native` (the default), `gluten`, or `comet`.

| `sparkVersion` | `spark.quanton.accelerator` | Image value |
|---|---|---|
| `3.x` | `native` (default) | `onehouseConfig.quantonSparkImage` |
| `3.x` | `gluten` | `onehouseConfig.quantonOperatorOpenSourceGlutenImage` |
| `3.x` | `comet` | `onehouseConfig.quantonOperatorOpenSourceCometImage` |
| `4.x` | `native` (default) | `onehouseConfig.quantonSpark4Image` |
| `4.x` | `comet` | `onehouseConfig.quantonOperatorOpenSourceCometSpark4Image` |
| `4.x` | `gluten` | Unsupported. Gluten has no Spark 4 image. |

Declare the version Quanton ships, `3.5.x` or `4.1.x`. Another minor of the same major still runs, on that line's image, and the operator logs the mismatch. A different major, such as `2.4.8` or `5.0.0`, is rejected.

Example of a Spark 4 job that runs the OSS Comet engine:

```yaml
apiVersion: quantonsparkoperator.onehouse.ai/v1beta2
kind: QuantonSparkApplication
metadata:
  name: spark4-comet-example
spec:
  sparkApplicationSpec:
    sparkVersion: "4.1.0"
    sparkConf:
      spark.quanton.accelerator: "comet"
```

Quote the version. An unquoted `sparkVersion: 4.1` is a YAML number, and the job is rejected.

The operator never falls back to another image. A job fails at submission in these cases:

- `sparkVersion` is missing, or its major version is neither `3` nor `4`.
- The accelerator value is not `native`, `gluten`, or `comet`.
- The combination does not exist, such as `gluten` on Spark 4.1.
- The image for that combination is empty, which means Onehouse does not offer that engine in your deployment. Contact Onehouse support.

Each failure is reported on the job. Run `kubectl describe quantonsparkapplication <name>` and read the `SubmissionFailed` event, which names the field to fix:

```
sparkVersion is required in spec.sparkApplicationSpec: set it to 3.5.x for Spark 3, or 4.1.x for Spark 4
unsupported sparkVersion "5.0.0": supported versions are 3.5.x (Spark 3) and 4.1.x (Spark 4)
spark.quanton.accelerator=gluten is not supported on Spark 4.1 (supported on Spark 4.1: native, comet)
```

## PySpark

For running PySpark workloads and selecting a specific Python version (3.9, 3.11, or 3.12), see the [PySpark guide](pyspark.md).

## Full Example

```yaml
onehouseConfig:
  mtls:
    clientCert: |
      -----BEGIN CERTIFICATE-----
      ...
      -----END CERTIFICATE-----
    clientKey: |
      -----BEGIN PRIVATE KEY-----
      ...
      -----END PRIVATE KEY-----
  imagePullSecrets:
    accessToken: "your-docker-access-token"
  quantonSparkImage: "dist.onehouse.ai/onehouseai/quanton-spark:quanton-operator-release-v0.2.0-al2023"
  enableAIAgent: true

quantonOperator:
  jobNamespaces:
    - data-jobs
  replicas: 1
  resources:
    requests:
      cpu: 100m
      memory: 256Mi
    limits:
      cpu: 500m
      memory: 512Mi
  annotations:
    team: "data-engineering"
  nodeSelector:
    workload: "batch"
```

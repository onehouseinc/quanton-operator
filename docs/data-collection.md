# Data Collection

The operator and the Spark drivers it launches send the following to the Onehouse control plane over mTLS. Nothing else is sent to Onehouse: no table data, query results, query text or plans, driver/executor logs, Spark event logs, or Spark UI data.

1. **Job spec.** When a QuantonSparkApplication is created and on each run, the operator sends its name, namespace and `sparkApplicationSpec` for display in the job's Manifest tab. The QuantonSparkApplication's own labels, annotations and status are not sent, except the value of a `region` annotation if you set one. Credentials in `sparkConf`, `hadoopConf`, env values, JVM options and job `arguments` are masked before sending; everything else in `sparkApplicationSpec` is sent as written. See [Spark Parameter Masking](/docs/configurations.md#spark-parameter-masking) for exactly what is masked and how to control it. Pass credentials through Kubernetes Secrets so only the Secret's name reaches Onehouse.

2. **Run metadata.** For each run: run ID, phase, and start/end times, plus the UID of the operator's namespace, the Spark and operator image names, and the Helm chart version.

3. **Cost-savings report.** At the end of each run, the Spark driver sends a summary used for the Projected Savings view: Spark application ID and name, application start and end times, actual and estimated baseline runtime, time saved, total and accelerated stage counts, executor instance type, cores, counts and hours, and per executor its ID, instance type, cores, uptime and add/remove times.

4. **Resource usage metrics.** A kube-state-metrics sidecar reports CPU/memory requests and limits, pod phase, and all pod labels for every pod (not only Spark pods) in the namespaces set in `quantonOperator.jobNamespaces`, or in all namespaces if that list is empty. Each series carries namespace, pod, container and node names. These are used for billing in the enterprise version. More information is [here](/docs/metrics.md).

5. **Operator health metrics.** The operator pushes its own Prometheus metrics (reconciliation, submission and control-plane call counters and latencies, plus standard controller, Go and process metrics) every 15 seconds. More information is [here](/docs/metrics.md).

6. **AI Agent.** No usage data is sent to Onehouse for the Spark AI agent, which runs inside your Kubernetes cluster. When you use it, the agent sends driver state (stages, executors, tasks and SQL plans) from your browser to the LLM provider you configure, with your own API key. For more information, visit [Quanton AI Agent documentation](https://quanton.dev/docs/agent-ai/).

7. **Scarf.** The documentation uses a Scarf pixel to collect anonymous usage data, to understand how the docs are used and where to focus improvements. Scarf fully supports the GDPR. The privacy policy of Scarf is available at https://about.scarf.sh/privacy-policy.

Your cluster also pulls the operator and Spark images from Onehouse's registries.

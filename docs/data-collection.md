# Data Collection

Everything below is sent over mTLS to the Onehouse control plane. Nothing else leaves your cluster: no table data, query results, query text or plans, driver/executor logs, Spark event logs, or Spark UI data.

1. **Job spec.** When a QuantonSparkApplication is created and on each run, the operator sends its name, namespace and `sparkApplicationSpec` for display in the job's Manifest tab. Labels, annotations and status are not sent. Credentials in `sparkConf`, `hadoopConf`, env values and job `arguments` are masked before sending — see [Spark Parameter Masking](/docs/configurations.md#spark-parameter-masking) for exactly what is masked and how to control it. Pass credentials through Kubernetes Secrets so only the Secret's name reaches Onehouse.

2. **Run status.** For each run: run ID, phase, and start/end times.

3. **Cost-savings report.** At the end of each run, the Spark driver sends a summary used for the Projected Savings view: Spark application ID and name, actual and estimated baseline runtime, time saved, total and accelerated stage counts, and executor instance type, cores, counts and hours.

4. **Resource usage metrics.** A kube-state-metrics sidecar reports CPU/memory requests and limits, pod phase, and pod labels for pods in the namespaces set in `quantonOperator.jobNamespaces`. Each series carries namespace, pod, container and node names. These are used for billing in the enterprise version. More information is [here](/docs/metrics.md).

5. **Operator health metrics.** The operator pushes its own Prometheus metrics (reconciliation, submission and control-plane call counters and latencies, plus standard controller, Go and process metrics) every 15 seconds. More information is [here](/docs/metrics.md).

6. **AI Agent.** No usage data is collected for the Spark AI agent. The AI agent runs entirely within your Kubernetes cluster. For more information about the AI agent, visit [Quanton AI Agent documentation](https://quanton.dev/docs/agent-ai/).

7. **Scarf.** The operator uses Scarf to collect anonymous usage data (pixel and package tracking) to better understand how users use the system, the website, and the docs and where to focus improvements next. Scarf fully supports the GDPR. The privacy policy of Scarf is available at https://about.scarf.sh/privacy-policy.

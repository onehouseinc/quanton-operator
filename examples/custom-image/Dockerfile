# Build on the Quanton engine image that matches the job's sparkVersion and accelerator.
ARG QUANTON_BASE_IMAGE=dist.onehouse.ai/onehouseai/quanton-spark:quanton-operator-release-v0.2.0-al2023
FROM ${QUANTON_BASE_IMAGE}

COPY custom_image_job.py /opt/app/custom_image_job.py

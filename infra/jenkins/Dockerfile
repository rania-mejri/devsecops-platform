# Image Jenkins avec : Docker CLI, Trivy, Python (pour les tests) et les plugins utiles
FROM jenkins/jenkins:lts-jdk17

USER root

# Outils de base + Python pour exécuter les tests de l'application
RUN apt-get update && apt-get install -y --no-install-recommends \
        ca-certificates curl gnupg lsb-release python3 python3-venv python3-pip \
    && rm -rf /var/lib/apt/lists/*

# Docker CLI (le moteur reste celui de ta machine, via le socket monté)
RUN install -m 0755 -d /etc/apt/keyrings \
    && curl -fsSL https://download.docker.com/linux/debian/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg \
    && echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/debian $(lsb_release -cs) stable" \
       > /etc/apt/sources.list.d/docker.list \
    && apt-get update && apt-get install -y --no-install-recommends docker-ce-cli \
    && rm -rf /var/lib/apt/lists/*

# Trivy (scanner de vulnérabilités, secrets et mauvaises configurations)
RUN curl -sfL https://raw.githubusercontent.com/aquasecurity/trivy/main/contrib/install.sh \
    | sh -s -- -b /usr/local/bin

# Plugins Jenkins
RUN jenkins-plugin-cli --plugins \
    workflow-aggregator \
    git \
    pipeline-stage-view \
    sonar \
    docker-workflow \
    htmlpublisher \
    junit \
    timestamper

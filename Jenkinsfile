// Pipeline DevSecOps : tests -> Trivy (code) -> SonarQube -> Quality Gate
//                      -> build image -> Trivy (image) -> déploiement -> smoke test
// Chaque contrôle de sécurité BLOQUE le déploiement s'il échoue.

pipeline {
    agent any

    environment {
        IMAGE_NAME   = 'notes-api'
        IMAGE_TAG    = "${env.BUILD_NUMBER}"
        TRIVY_CACHE  = '/root/.cache/trivy'
        TRIVY_FLAGS  = '--severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 --ignorefile .trivyignore'
    }

    options {
        timestamps()
        timeout(time: 30, unit: 'MINUTES')
        buildDiscarder(logRotator(numToKeepStr: '15'))
    }

    stages {

        stage('Checkout') {
            steps {
                checkout scm
                sh 'mkdir -p reports'
            }
        }

        stage('Tests unitaires + couverture') {
            steps {
                dir('app') {
                    sh '''
                        python3 -m venv .venv
                        . .venv/bin/activate
                        pip install -q -r requirements-dev.txt
                        pytest --junitxml=test-results.xml \
                               --cov=src --cov-report=xml:coverage.xml
                    '''
                }
            }
            post {
                always { junit 'app/test-results.xml' }
            }
        }

        stage('Trivy - code, dépendances, secrets') {
            steps {
                // Analyse le dépôt : CVE des dépendances, secrets oubliés, Dockerfile mal configuré
                sh '''
                    set +e
                    trivy fs --cache-dir $TRIVY_CACHE \
                        --scanners vuln,secret,misconfig \
                        --skip-dirs infra --skip-dirs app/.venv \
                        --format table --output reports/trivy-fs.txt \
                        $TRIVY_FLAGS .
                    rc=$?
                    cat reports/trivy-fs.txt
                    exit $rc
                '''
            }
        }

        stage('SonarQube - analyse statique') {
            steps {
                script {
                    def scannerHome = tool 'SonarScanner'
                    withSonarQubeEnv('sonarqube') {
                        sh "${scannerHome}/bin/sonar-scanner"
                    }
                }
            }
        }

        stage('Quality Gate') {
            steps {
                timeout(time: 5, unit: 'MINUTES') {
                    // Attend la réponse du webhook SonarQube ; stoppe le pipeline si "Failed"
                    waitForQualityGate abortPipeline: true
                }
            }
        }

        stage('Build image Docker') {
            steps {
                dir('app') {
                    sh 'docker build --pull --no-cache -t $IMAGE_NAME:$IMAGE_TAG -t $IMAGE_NAME:latest .'
                }
            }
        }

        stage('Trivy - image') {
            steps {
                // Analyse l'image finale : paquets de l'OS + librairies Python
                sh '''
                    set +e
                    trivy image --cache-dir $TRIVY_CACHE \
                        --format table --output reports/trivy-image.txt \
                        $TRIVY_FLAGS $IMAGE_NAME:$IMAGE_TAG
                    rc=$?
                    cat reports/trivy-image.txt
                    exit $rc
                '''
            }
        }

        stage('Déploiement') {
            steps {
                sh '''
                    docker rm -f notes-api || true
                    docker run -d --name notes-api \
                        --network devsecops \
                        -p 5000:5000 \
                        --read-only --tmpfs /tmp \
                        --cap-drop ALL --security-opt no-new-privileges \
                        --restart unless-stopped \
                        $IMAGE_NAME:$IMAGE_TAG
                '''
            }
        }

        stage('Smoke test') {
            steps {
                sh '''
                    for i in $(seq 1 10); do
                        curl -fsS http://notes-api:5000/health && exit 0
                        sleep 3
                    done
                    echo "L'application ne répond pas" && exit 1
                '''
            }
        }
    }

    post {
        always {
            archiveArtifacts artifacts: 'reports/*.txt', allowEmptyArchive: true
        }
        success { echo "✅ Déployé : http://localhost:5000/health (image ${IMAGE_NAME}:${IMAGE_TAG})" }
        failure { echo '❌ Pipeline bloqué : voir le stage en rouge et les rapports archivés.' }
    }
}

# Plateforme DevSecOps — Jenkins · SonarQube · Trivy

Pipeline CI/CD qui **analyse automatiquement la sécurité du code et des images avant chaque déploiement**.
Tout tourne en local avec Docker Desktop : 0 €, aucune carte bancaire.

```
 git push ─► Jenkins
              ├─ 1. Tests unitaires + couverture (pytest)
              ├─ 2. Trivy fs      → CVE des dépendances, secrets, Dockerfile   ┐
              ├─ 3. SonarQube     → bugs, vulnérabilités, code smells          │ un échec
              ├─ 4. Quality Gate  → seuils définis dans SonarQube              │ = pas de
              ├─ 5. Build de l'image Docker                                    │ déploiement
              ├─ 6. Trivy image   → CVE de l'OS et des librairies              ┘
              ├─ 7. Déploiement (conteneur durci : non-root, read-only, cap-drop)
              └─ 8. Smoke test /health
```

## Structure

```
devsecops-platform/
├── Jenkinsfile                 # le pipeline
├── sonar-project.properties    # config SonarQube
├── .trivyignore                # CVE acceptées (avec justification)
├── app/                        # API Flask de démonstration + tests + Dockerfile
└── infra/
    ├── docker-compose.yml      # Jenkins + SonarQube + PostgreSQL
    └── jenkins/Dockerfile      # Jenkins + Docker CLI + Trivy + Python
```

## Prérequis (Windows)

- **Docker Desktop** avec le moteur WSL2 activé, au moins **6 Go de RAM** alloués.
- **Git** et un compte GitHub.
- SonarQube (Elasticsearch) exige ce réglage. Dans PowerShell :
  ```powershell
  wsl -d docker-desktop sysctl -w vm.max_map_count=262144
  ```
  À refaire après chaque redémarrage de Docker Desktop (ou à ajouter dans `%USERPROFILE%\.wslconfig` :
  `[wsl2]` puis `kernelCommandLine = "sysctl.vm.max_map_count=262144"`).

## Étape 1 — Mettre le code sur GitHub

```powershell
cd devsecops-platform
git init
git add .
git commit -m "Initialisation plateforme DevSecOps"
git branch -M main
git remote add origin https://github.com/<ton-compte>/devsecops-platform.git
git push -u origin main
```

## Étape 2 — Démarrer la plateforme

```powershell
cd infra
docker compose up -d --build
```

- Jenkins : http://localhost:8080 — mot de passe initial :
  `docker exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword`
  → « Install suggested plugins » puis crée ton compte admin.
- SonarQube : http://localhost:9000 — `admin` / `admin` (il demande d'en changer). Le démarrage prend 1 à 2 min.

## Étape 3 — Configurer SonarQube

1. **Token** : avatar → *My Account* → *Security* → *Generate Token* (type *Global Analysis Token*). Copie-le.
2. **Webhook** (indispensable pour le Quality Gate) : *Administration* → *Configuration* → *Webhooks* → *Create*
   - Name : `jenkins`
   - URL : `http://jenkins:8080/sonarqube-webhook/`  ← le `/` final compte

## Étape 4 — Configurer Jenkins

1. *Manage Jenkins* → *Credentials* → *System* → *Global* → *Add Credentials*
   - Kind : **Secret text**, Secret : le token SonarQube, ID : `sonar-token`
2. *Manage Jenkins* → *System* → section **SonarQube servers**
   - Coche *Environment variables*, *Add SonarQube* :
     Name **`sonarqube`**, URL **`http://sonarqube:9000`**, token : `sonar-token`
3. *Manage Jenkins* → *Tools* → **SonarQube Scanner installations** → *Add*
   - Name **`SonarScanner`**, coche *Install automatically*

> Les noms `sonarqube` et `SonarScanner` doivent être identiques à ceux du Jenkinsfile.

## Étape 5 — Créer le job

*New Item* → nom `devsecops-notes-api` → **Pipeline**
- *Pipeline* → Definition : **Pipeline script from SCM** → SCM : Git → URL de ton dépôt → branche `*/main`
- Script Path : `Jenkinsfile`
- (Optionnel) *Build Triggers* → *Poll SCM* : `H/5 * * * *` pour lancer le pipeline à chaque push.

Clique **Build Now**. Le premier lancement est plus long (Trivy télécharge sa base de vulnérabilités).
Si tout est vert : http://localhost:5000/health

## Étape 6 — Prouver que la sécurité bloque vraiment

C'est la partie à montrer en entretien. Teste chaque barrière une par une :

| Test | Modification | Stage qui doit bloquer |
|---|---|---|
| Dépendance vulnérable | `flask==2.2.2` dans `app/requirements.txt` | Trivy fs |
| Secret oublié | ajouter `AWS_SECRET = "AKIA..."` (une vraie forme de clé AWS) dans `app.py` | Trivy fs (secret) |
| Image de base vieille | `FROM python:3.8-slim-buster` dans `app/Dockerfile` | Trivy image |
| Code dangereux | ajouter une route qui fait `eval(request.args["x"])` | Quality Gate SonarQube |
| Test cassé | modifier une assertion | Tests unitaires |

Fais une capture du pipeline rouge, corrige, puis une capture du pipeline vert.

## Pistes pour aller plus loin

- **Quality Gate personnalisé** dans SonarQube (ex. couverture ≥ 80 %, 0 vulnérabilité).
- **Rapports HTML** Trivy (`--format template`) publiés avec le plugin HTML Publisher.
- **Hadolint** pour linter les Dockerfile, **Gitleaks** pour l'historique Git.
- **SBOM** : `trivy image --format cyclonedx` et archivage de l'inventaire des composants.
- **Signature d'image** avec Cosign avant le déploiement.
- **Registry local** (`registry:2`) et déploiement sur un cluster **kind/minikube** au lieu de `docker run`.
- Version **GitLab CI** du même pipeline pour comparer les deux outils.

## Note de sécurité

Jenkins tourne en `root` avec le socket Docker monté : c'est acceptable pour un labo local,
**pas en production** (là on utilise des agents dédiés, rootless, ou Kaniko pour construire les images).

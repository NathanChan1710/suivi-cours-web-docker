# Suivi des cours — Web-App

Application en français pour organiser ses cours, séances et supports PDF. Elle est composée de deux APIs FastAPI, d'une interface React et d'une base PostgreSQL 16.

## Livrables Web-App

- [Besoin et lexique](doc/page1.md)
- [UML et architecture](doc/page2.md) et [modèle JDL](course.jdl)
- [Croquis](screenshots/croquis.svg) et captures dans [screenshots](screenshots)
- [Contrats OpenAPI](doc/contracts)
- [Décisions GRILL-ME](doc/decisions.md) et [journal des prompts](doc/prompts.md)
- [Préparation orale](doc/oral.md), [checklist](doc/checklist.md) et [vidéo de démonstration](video.mp4)

### Aperçu

![Liste des cours](screenshots/mes-cours.png)

![Détail d’un cours](screenshots/detail-cours.png)

![Statistiques](screenshots/statistiques.png)

AG Grid présente les cours et les séances. Highcharts affiche la répartition du temps par cours. Le frontend conserve fetch. Les modèles et croquis ont été ajoutés après la première version applicative.

Le workflow conservé utilise develop et feature/*. Le cahier des charges Web-App demande un push direct sur main avec rebase. Cet écart reste à faire valider par les enseignants.

## Architecture

```text
Navigateur → frontend (Nginx / React)
                 ├── /api/courses → courses-api (FastAPI / SQLAlchemy)
                 │                       ├── PostgreSQL 16
                 │                       └── volume de PDF
                 └── /api/stats → stats-api (FastAPI)
                                         └── HTTP vers courses-api
```

`courses-api` est la source de vérité pour les cours, séances et documents. `stats-api` appelle `http://courses-api:8000/api/courses` par le DNS du réseau Compose/Kubernetes et calcule ses agrégats à la demande. Il n'y a pas d'authentification : une instance correspond à un espace étudiant partagé.

## Lancer en local

Prérequis : Docker avec le plugin Compose.

```bash
docker compose up --build
```

Ouvrir [http://localhost:8080](http://localhost:8080). Les migrations Alembic sont appliquées au démarrage de `courses-api`. PostgreSQL et les PDF sont conservés dans des volumes nommés. Pour réinitialiser les données, arrêter la stack puis supprimer les volumes avec `docker compose down -v`.

Compose utilise un mot de passe local de démonstration par défaut. Pour le remplacer, copier `.env.example` vers `.env`, puis définir le même mot de passe dans `POSTGRES_PASSWORD` et `DATABASE_URL`. Ne jamais commiter `.env`.

## API

Les documentations interactives sont disponibles sur `http://localhost:8001/docs` (courses-api) et `http://localhost:8002/docs` (stats-api). Les routes principales :

| Méthode | Route | Fonction |
| --- | --- | --- |
| GET / POST | `/api/courses` | Lister / créer un cours |
| GET / PATCH / DELETE | `/api/courses/{id}` | Lire, modifier ou supprimer un cours |
| POST | `/api/courses/{id}/sessions` | Ajouter une séance |
| PATCH / DELETE | `/api/courses/{id}/sessions/{session_id}` | Modifier ou supprimer une séance |
| POST / GET | `/api/courses/{id}/documents` | Déposer ou lister les PDF (20 Mo max.) |
| GET | `/api/courses/{id}/documents/{document_id}/preview` | Prévisualiser un PDF |
| DELETE | `/api/courses/{id}/documents/{document_id}` | Supprimer un PDF |
| GET | `/api/stats` | Obtenir les agrégats de temps et de séances |

Les endpoints de santé sont `/health`. Les deux APIs exposent également leur OpenAPI sur `/docs` dans le réseau interne.

## Vérifications du développement

Depuis `services/courses-api`, installer les dépendances de développement puis lancer `python -m pytest -q`. Les tests ordinaires utilisent SQLite en mémoire. Pour exécuter aussi le test des migrations et de la persistance PostgreSQL, définir `TEST_DATABASE_URL` vers une base de test PostgreSQL 16 dont le compte peut créer un schéma temporaire. Sans cette variable, ce test est ignoré. La CI fournit une base de test automatiquement.

Depuis `services/stats-api`, installer `requirements-dev.txt` puis lancer `python -m pytest -q`. Depuis `services/frontend`, lancer `npm ci`, `npm run test`, `npm run test:e2e` puis `npm run build`. Playwright utilise Google Chrome installé localement.

Pour une démonstration complète, démarrer Compose, créer un cours et une séance de 90 minutes, déposer un PDF puis ouvrir les statistiques. Redémarrer avec `docker compose restart` et vérifier que le cours et le PDF sont toujours disponibles.

## Déploiement Kubernetes local

Exemple avec Minikube; activer le contrôleur ingress et utiliser le stockage par défaut du cluster pour les documents :

```bash
minikube start
minikube addons enable ingress
```

Construire les images dans l'environnement Docker de Minikube et les référencer dans `deploy/applications.yaml` (remplacer `your-github-user/suivi-cours` par `ghcr.io/<owner>/<repo>`; ou utiliser les images déjà publiées dans GHCR) :

```bash
minikube image build -t ghcr.io/your-github-user/suivi-cours/courses-api:latest services/courses-api
minikube image build -t ghcr.io/your-github-user/suivi-cours/stats-api:latest services/stats-api
minikube image build -t ghcr.io/your-github-user/suivi-cours/frontend:latest services/frontend
```

Créer d'abord le Secret hors du dépôt. Exemple interactif (le terminal demande le mot de passe) :

```bash
read -s POSTGRES_PASSWORD
kubectl apply -f deploy/namespace.yaml
kubectl create secret generic suivi-cours-secrets -n suivi-cours \
  --from-literal=POSTGRES_PASSWORD="$POSTGRES_PASSWORD" \
  --from-literal=DATABASE_URL="postgresql+psycopg://courses:${POSTGRES_PASSWORD}@postgres:5432/courses"
kubectl create secret docker-registry ghcr-pull-secret -n suivi-cours \
  --docker-server=ghcr.io --docker-username="$GHCR_USERNAME" --docker-password="$GHCR_READ_TOKEN"
unset POSTGRES_PASSWORD
```

Pour la commande GHCR, renseigner `GHCR_USERNAME` et `GHCR_READ_TOKEN` avec un compte et un jeton ayant le droit `read:packages`. Si les images sont publiques, le registre ne requiert pas de jeton; l'objet `ghcr-pull-secret` reste référencé par les Pods.

Puis appliquer les manifests :

```bash
kubectl apply -f deploy/configmap.yaml
kubectl apply -f deploy/persistent-volumes.yaml
kubectl apply -f deploy/applications.yaml
kubectl apply -f deploy/ingress.yaml
kubectl get pods,pvc -n suivi-cours
```

Ajouter `cours.local` à l'adresse IP de Minikube dans `/etc/hosts` (`minikube ip`), puis ouvrir `http://cours.local`. Le volume PostgreSQL est un `hostPath` pour Minikube; le PVC des documents utilise le StorageClass par défaut. Pour un cluster distant, adapter le PV/StorageClass au stockage du fournisseur. `deploy/secret.example.yaml` documente les clés attendues et contient uniquement des valeurs factices.

## CI/CD GitHub Actions

- Push et pull request vers `develop` : tests des deux APIs, build frontend et validation Compose.
- Push d'un tag `v*` : construction et publication des trois images dans GHCR.
- Le déploiement automatique se déclenche si les secrets GitHub `KUBECONFIG_B64` (kubeconfig encodé en base64), `POSTGRES_PASSWORD`, `GHCR_USERNAME` et `GHCR_READ_TOKEN` (jeton avec `read:packages`) sont configurés. Le workflow crée le Secret de pull GHCR dans le cluster. Sans ces secrets, les images sont publiées et le déploiement est ignoré.
- Le workflow attend une organisation des branches `main` protégée et `develop` comme branche de travail. Créer les branches `feature/*`, merger dans `develop`, puis taguer un commit de `main` pour une release.

## Utilisation de l'IA

OpenAI Codex a été utilisé comme assistant pour élaborer l'architecture, générer une première version du code applicatif, des tests, des manifests Docker/Kubernetes, du workflow CI/CD et de cette documentation. Le code doit être relu, testé et expliqué par l'étudiant; les choix et erreurs éventuelles restent à valider avant présentation. Aucun secret ou identifiant d'accès n'a été transmis à l'outil.

## Refaire les captures et la vidéo

Lancer les services de l’application et le serveur Vite de développement sur le port 5173. Depuis `services/frontend`, définir `FFMPEG` vers un exécutable ffmpeg puis lancer `node scripts/capture-demo.mjs`. Le script utilise Chrome et crée des données de démonstration dans l’instance active. Utiliser une base dédiée à la démonstration. La vidéo est un parcours guidé avec légendes, sans voix off.

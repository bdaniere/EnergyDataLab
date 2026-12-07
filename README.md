# EnergyDataLab

Laboratoire d'apprentissage du Data Engineering appliqué aux données
énergétiques européennes. Cette première étape utilise Airbyte, BigQuery
et dbt Core ; Kafka et les autres composants viendront plus tard.

## Démarrer

1. Disposer de Docker et d'Airbyte local. La méthode officielle utilise
   `abctl` et un cluster Kubernetes dans Docker, pas Docker Compose.
2. Créer un projet BigQuery **Sandbox sans facturation** et un dataset.
3. Importer le manifeste dans le Connector Builder, créer la destination et
   lancer une synchronisation manuelle.
4. Suivre les vérifications et les limites dans le
   [guide de démarrage](docs/demarrage.md).

Airbyte et BigQuery sont des services distincts : Docker héberge Airbyte
localement, pas BigQuery. La configuration et les identifiants du projet
Google restent propres à chaque utilisateur et ne doivent pas être
commités.

## dbt Core et BigQuery

Le service `dbt` de [Docker Compose](infra/docker-compose.yml) est exécuté
à la demande ; il ne remplace ni ne démarre Airbyte. Le projet dbt est dans
[dbt/](dbt/) : les futures vues Silver cibleront le dataset configuré dans
`DBT_BIGQUERY_DATASET`, tandis que les données chargées par Airbyte restent
dans le dataset Bronze. Le projet ne contient pas encore de modèle.

L'image locale installe dbt Core et l'adaptateur BigQuery avec `uv`, sans
installer dbt sur la machine. Leurs versions et dépendances sont verrouillées
dans [uv.lock](infra/dbt/uv.lock).

Si `infra/.env` n'existe pas, copier le modèle
[infra/.env.example](infra/.env.example) vers `infra/.env`. Indiquer dans ce
fichier **le chemin absolu** de la clé JSON du compte de service BigQuery
existant, conservée hors du dépôt. Ne pas copier le contenu de la clé dans
un fichier versionné, la partager, ni l'afficher dans les logs. La clé est
montée en lecture seule uniquement dans le conteneur dbt.

Renseigner `DBT_BIGQUERY_PROJECT`, `DBT_BIGQUERY_DATASET` et
`DBT_BIGQUERY_RAW_DATASET` dans `infra/.env` : ces valeurs sont obligatoires
et propres à chaque utilisateur. Le paramètre `DBT_BIGQUERY_LOCATION` est
également configurable. Adapter aussi
`DBT_UID` et `DBT_GID` aux résultats de `id -u` et `id -g` : ces identifiants
évitent que les fichiers générés par dbt appartiennent à root. Le fichier
`infra/.env` est ignoré par Git ; le modèle est destiné à être versionné.
Pour l'interpolation Compose, une variable déjà exportée dans le terminal
prend priorité sur le fichier.

Depuis la racine du dépôt :

```bash
./scripts/dbt-compose.sh build dbt
```

Le script [dbt-compose.sh](scripts/dbt-compose.sh) vérifie que `infra/.env`
existe avant d'exécuter Docker Compose. Il transmet les arguments à Compose
et fonctionne aussi depuis un autre répertoire. Une commande Compose directe
contourne cette vérification lors de la construction de l'image.

Après modification de [pyproject.toml](infra/dbt/pyproject.toml), mettre à
jour le verrou avec `uv lock --project infra/dbt`, puis reconstruire l'image.
La construction vérifie que le verrou correspond au manifeste.

```bash
./scripts/dbt-compose.sh run --rm dbt --version
./scripts/dbt-compose.sh run --rm dbt debug
```

`--version` vérifie l'installation ; `debug` teste aussi la connexion Google
et lance un petit job BigQuery. Vérifier les permissions du compte de service
et les limites Sandbox avant de l'exécuter. Ne pas activer la facturation.
Si le dataset cible n'existe pas, le créer dans la région configurée avec les
droits appropriés avant de construire des modèles ; aucune ressource BigQuery
n'est créée par ce dépôt à l'installation.

Après synchronisation Airbyte, lancer les tests des sources brutes :

```bash
./scripts/dbt-compose.sh run --rm dbt test
```

Ils vérifient notamment que la table éCO2mix n'est pas vide et que l'instantané
météo contient 720 heures UTC distinctes et des tableaux de même longueur.
Les mesures météo manquantes restent autorisées. Ces tests exécutent des
requêtes BigQuery et consomment du quota ; les contrôles des futures vues
seront ajoutés avec leurs modèles.

Les modèles seront matérialisés en vues par défaut. Le Sandbox interdit
notamment les opérations DML comme `MERGE` et `DELETE` : la compatibilité
des matérialisations et de leur SQL généré devra être vérifiée avant usage.
Les dossiers générés `dbt/target`, `dbt/logs` et `dbt/dbt_packages` ne sont
pas à commiter.

## Tests et intégration continue

Le [workflow GitHub Actions](.github/workflows/airbyte-tests.yml) exécute
les tests des connecteurs à chaque push et pull request, ainsi que sur
déclenchement manuel. Il utilise l'image Airbyte `7.28.2` épinglée et
simule les API sans accès réseau pendant les tests ; aucun secret Google
n'est nécessaire.

Pour lancer la même suite localement depuis la racine du dépôt :

```bash
docker run --rm --network none --entrypoint python \
  -v "$PWD:/workspace:ro" -w /workspace \
  airbyte/source-declarative-manifest:7.28.2@sha256:f30cf2745046c06dd1e903742d835d13faea085354690679d06cab083d5a63c7 \
  -m unittest discover -s tests -p 'test_*.py' -v
```

La CI ne teste ni les API réelles, ni l'interface Airbyte, ni l'écriture ou
les vues SQL dans BigQuery. Le téléchargement initial de l'image Docker
nécessite un accès réseau.

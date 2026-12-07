# EnergyDataLab

Laboratoire d'apprentissage du Data Engineering appliqué aux données
énergétiques européennes. Cette première étape se concentre sur Airbyte et
BigQuery ; Kafka, dbt et les autres composants viendront plus tard.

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

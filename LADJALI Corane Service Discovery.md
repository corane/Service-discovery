# Compte-rendu de TP : Prometheus - Découverte Dynamique (Service Discovery)

Ce document présente la mise en place de la découverte dynamique de cibles (Service Discovery) dans Prometheus, d'abord via un fichier JSON (`file_sd`), puis via une API HTTP (`http_sd`), en utilisant le **Blackbox Exporter** comme proxy pour vérifier la disponibilité des sites web.

---

## Partie 1 : Découverte par fichier (`file_sd`)

### 1. Fichiers créés et modifiés
**Fichier de cibles JSON (`/etc/prometheus/targets.json`) :**
Ce fichier contient la liste initiale des sites à surveiller ainsi que des labels personnalisés.

```json
[
  {
    "targets": [
      "[https://example.com](https://example.com)",
      "[https://www.wikipedia.org](https://www.wikipedia.org)",
      "[https://www.openstreetmap.org](https://www.openstreetmap.org)"
    ],
    "labels": {
      "env": "tp_file_sd",
      "projet": "supervision"
    }
  }
]
Configuration du Job dans prometheus.yml :

YAML
  - job_name: 'blackbox-file-sd'
    metrics_path: /probe
    params:
      module: [http_2xx]
    file_sd_configs:
      - files:
          - '/etc/prometheus/targets.json'
        refresh_interval: 10s
    relabel_configs:
      - source_labels: [__address__]
        target_label: __param_target
      - source_labels: [__param_target]
        target_label: instance
      - target_label: __address__
        replacement: 127.0.0.1:9115
Partie 2 : Découverte par HTTP (http_sd)
1. Scripts et Configuration
Service HTTP en Python / Flask (serveur_http.py) :
Ce script simule une API renvoyant dynamiquement la liste des cibles au format attendu par Prometheus.

Python
from flask import Flask, jsonify

app = Flask(__name__)

@app.route('/targets')
def get_targets():
    targets = [
        {
            "targets": [
                "[https://example.com](https://example.com)",
                "[https://www.wikipedia.org](https://www.wikipedia.org)",
                "[https://www.openstreetmap.org](https://www.openstreetmap.org)"
            ],
            "labels": {
                "env": "tp_http_sd",
                "methode": "api_python"
            }
        }
    ]
    return jsonify(targets)

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
Configuration du Job dans prometheus.yml :

YAML
  - job_name: 'blackbox-http-sd'
    metrics_path: /probe
    params:
      module: [http_2xx]
    http_sd_configs:
      - url: '[http://127.0.0.1:5000/targets](http://127.0.0.1:5000/targets)'
        refresh_interval: 10s
    relabel_configs:
      - source_labels: [__address__]
        target_label: __param_target
      - source_labels: [__param_target]
        target_label: instance
      - target_label: __address__
        replacement: 127.0.0.1:9115
Explication du fonctionnement technique (Blackbox Exporter)
Dans les deux modes de découverte, Prometheus ne scrape pas directement les sites web. Il utilise un mécanisme de réécriture des labels (relabel_configs) pour déléguer cette tâche au Blackbox Exporter :

L'URL découverte (ex: https://example.com) est extraite de __address__ et placée dans le paramètre d'URL __param_target.

Cette même URL est assignée au label instance pour un affichage propre dans Prometheus/Grafana.

L'adresse de destination réelle (__address__) est remplacée par celle du Blackbox Exporter (127.0.0.1:9115).
Prometheus effectue donc sa requête finale vers : http://127.0.0.1:9115/probe?module=http_2xx&target=https://example.com.

Tests réalisés et Dynamisme
Vérifications dans l'interface : Les cibles sont bien visibles dans Status > Targets (en statut UP) et dans Status > Service Discovery. Les labels personnalisés (env="tp_file_sd", etc.) remontent correctement.

Ajout / Retrait dynamique : Lorsqu'une URL est ajoutée ou retirée du fichier JSON ou modifiée dans le retour de l'API Python, le changement est détecté par Prometheus à l'expiration du refresh_interval (10s). La liste des cibles se met à jour automatiquement sans aucun redémarrage du service Prometheus.

Erreurs rencontrées et Résolutions (Troubleshooting)
Lors de la mise en place, deux erreurs principales liées au Blackbox Exporter ont été identifiées et résolues :

Erreur "400 Bad Request" (Unknown module "http_2xx") :

Symptôme : Les cibles apparaissaient en statut DOWN dans Prometheus avec une erreur HTTP 400.

Cause : Le module http_2xx, demandé par Prometheus dans ses requêtes de probe, n'était pas défini dans le fichier de configuration du Blackbox Exporter (/etc/blackbox/blackbox.yml).

Résolution : Ajout du module http_2xx dans la configuration du Blackbox Exporter avec le prober http et la méthode GET.

Erreur "Connection refused" au port 9115 :

Symptôme : Le processus Blackbox Exporter a crashé, fermant le port 9115. Les cibles Prometheus affichaient dial tcp 127.0.0.1:9115: connect: connection refused.

Cause : Lors de l'ajout du module, une erreur de syntaxe YAML a été introduite (la clé modules: était définie deux fois : mapping key "modules" already defined at line 1).

Résolution : Lancement manuel du binaire pour lire les logs d'erreur (/usr/local/bin/blackbox_exporter --config.file=...), suppression de la clé dupliquée, correction de l'indentation YAML, puis redémarrage propre du service. Les cibles sont alors passées en statut UP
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